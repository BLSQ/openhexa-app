"""Progress reporting for the copy flows.

The script (orchestrator + copiers) never writes to stdout or calls ``print``
directly. Instead it emits progress through a :class:`ProgressReporter` that each
entrypoint supplies:

* CLI -> :class:`StreamReporter` writing live to ``self.stdout``.
* Admin view -> :class:`BufferReporter`, rendered into the page after the run.
* Async job -> :class:`DatabaseReporter`, appending to the run record.
"""

import time
from datetime import datetime
from logging import getLogger
from typing import Literal, Protocol, runtime_checkable

from django.db.models import F, TextField, Value
from django.db.models.functions import Concat
from django.utils import timezone

from hexa.workspace_copier.models import WorkspaceCopyRun

Level = Literal["INFO", "WARNING", "ERROR"]

logger = getLogger(__name__)

HIDDEN_DETAILS = "details are in the server log"


def format_entry(timestamp: datetime, level: Level, message: str) -> str:
    """Render one log line, shared by every reporter so they can't drift apart."""
    prefix = "" if level == "INFO" else f"[{level}] "
    return f"{timestamp.strftime('%H:%M:%S')} {prefix}{message}"


@runtime_checkable
class ProgressReporter(Protocol):
    def log(self, message: str, *, level: Level = "INFO") -> None:
        ...

    def step(self, name: str, status: str) -> None:
        ...

    def describe(self, exc: Exception) -> str:
        ...


class BaseReporter:
    def log(self, message: str, *, level: Level = "INFO") -> None:
        raise NotImplementedError

    def info(self, message: str) -> None:
        self.log(message, level="INFO")

    def warning(self, message: str) -> None:
        self.log(message, level="WARNING")

    def error(self, message: str) -> None:
        self.log(message, level="ERROR")

    def step(self, name: str, status: str) -> None:
        """Record that the copier ``name`` reached ``status``.

        Only the async job keeps steps, to show the requester a short progress
        list; the other flows read the log lines.
        """

    def describe(self, exc: Exception) -> str:
        """Text of ``exc`` to put in a log line or a warning.

        Copiers go through this rather than formatting the exception, so a
        reporter read by someone who is not an administrator can hide it.
        """
        return str(exc).strip()


class NullReporter(BaseReporter):
    """Discards everything. Default so the script can run without a caller.

    Used in backend tests.
    """

    def log(self, message: str, *, level: Level = "INFO") -> None:
        pass


class StreamReporter(BaseReporter):
    """Write progress live to a stream (CLI: ``self.stdout``)."""

    def __init__(self, stream):
        self.stream = stream

    def log(self, message: str, *, level: Level = "INFO") -> None:
        self.stream.write(f"{format_entry(timezone.localtime(), level, message)}\n")
        self.stream.flush()


class BufferReporter(BaseReporter):
    """Collect lines in memory for rendering after the run.

    Used by the (synchronous) template copy admin view.
    """

    def __init__(self):
        self.entries: list[tuple[datetime, Level, str]] = []

    def log(self, message: str, *, level: Level = "INFO") -> None:
        self.entries.append((timezone.localtime(), level, message))

    def render(self) -> str:
        return "\n".join(
            format_entry(timestamp, level, message)
            for timestamp, level, message in self.entries
        )


class DatabaseReporter(BaseReporter):
    """Append progress to a :class:`WorkspaceCopyRun`'s logs (async job).

    A large copy logs one line per file, so lines are buffered and appended in
    batches rather than written one by one. Warnings and errors flush at once
    so problems show up on the run page without waiting for the next batch.
    """

    def __init__(
        self,
        run: WorkspaceCopyRun,
        *,
        flush_interval: float = 2.0,
        max_buffer: int = 50,
    ):
        self.run_id = run.pk
        # Any member can read their own app run, and an exception may name
        # internal hosts or queries.
        self.hide_exceptions = run.acts_as_requester
        self.flush_interval = flush_interval
        self.max_buffer = max_buffer
        self.buffer: list[str] = []
        self._last_flush = time.monotonic()
        self.steps: dict[str, str] = {}

    def log(self, message: str, *, level: Level = "INFO") -> None:
        self.buffer.append(format_entry(timezone.localtime(), level, message))
        if (
            level != "INFO"
            or len(self.buffer) >= self.max_buffer
            or time.monotonic() - self._last_flush >= self.flush_interval
        ):
            self.flush()

    def flush(self) -> None:
        if not self.buffer:
            return
        chunk = "".join(f"{line}\n" for line in self.buffer)
        self.buffer = []
        self._last_flush = time.monotonic()
        # Appending in SQL avoids re-reading and rewriting the whole log on
        # every flush, and can't overwrite a concurrent status update.
        WorkspaceCopyRun.objects.filter(pk=self.run_id).update(
            logs=Concat(F("logs"), Value(chunk), output_field=TextField()),
            updated_at=timezone.now(),
        )

    def describe(self, exc: Exception) -> str:
        if not self.hide_exceptions:
            return super().describe(exc)
        logger.warning("Workspace copy run %s: %r", self.run_id, exc)
        return HIDDEN_DETAILS

    def step(self, name: str, status: str) -> None:
        # Flushed first so the logs never lag behind the step they belong to.
        self.flush()
        self.steps[name] = status
        WorkspaceCopyRun.objects.filter(pk=self.run_id).update(
            steps=self.steps, updated_at=timezone.now()
        )
