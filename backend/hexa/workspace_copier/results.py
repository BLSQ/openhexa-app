"""Result dataclasses for a copy run, plus summary formatting.

Each resource copier records what it did/skipped/failed in its own per-resource
result, attached to the run-wide :class:`CopyResult`. The CLI and admin
views render that aggregate via :func:`format_summary`.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

BYTE_UNITS = ("B", "KiB", "MiB", "GiB", "TiB", "PiB")

TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S %Z"


def format_bytes(size: int) -> str:
    """Render a byte count for humans, e.g. 1437567641 -> '1.3 GiB'.

    Binary units, to match the storage backends' own limits (S3's single-part
    ceiling is 5 GiB, not 5 GB).
    """
    if size < 1024:
        return f"{size} B"
    value = float(size)
    for unit in BYTE_UNITS[1:]:
        value /= 1024
        if value < 1024:
            break
    return f"{value:.1f} {unit}"


class StepStatus(StrEnum):
    """Progress of one copier within a run, shown to the requester as a step."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    SUCCESS_WITH_WARNINGS = "SUCCESS_WITH_WARNINGS"
    SUCCESS_WITH_ERRORS = "SUCCESS_WITH_ERRORS"
    FAILED = "FAILED"
    """The copier raised: the run stopped there."""


@dataclass
class FilesResult:
    """What the files copier did, for the summary."""

    copied: list[tuple[str, int]] = field(default_factory=list)
    """(object_key, byte_size) for each file copied to target."""

    skipped: int = 0
    """Files already on target with the same key and size (re-run flow).

    A count rather than a list: on a re-run this is most of the bucket, and
    thousands of paths would drown the summary.
    """

    failed: list[tuple[str, str]] = field(default_factory=list)
    """(object_key, reason) whose download or upload failed; user must handle manually."""


@dataclass
class DatabaseResult:
    """What the database copier did, for the summary. At most one reason is set."""

    copied: bool = False

    skipped: str | None = None
    """Why the database was deliberately not copied (not on this server, target not empty)."""

    failed: str | None = None
    """Why the copy was attempted but failed; user must handle manually."""


@dataclass
class ConnectionsResult:
    """What the connections copier did, for the summary."""

    created: list[tuple[str, int]] = field(default_factory=list)
    """(slug, field_count) for each connection created on target."""

    skipped: list[str] = field(default_factory=list)
    """Slugs that already existed on target."""

    failed: list[str] = field(default_factory=list)
    """Slugs whose creation failed; user must handle manually."""

    warnings: list[str] = field(default_factory=list)
    """Human-readable warnings (e.g. secret fields created with no value)."""


@dataclass
class PipelinesResult:
    """What the pipelines copier did, for the summary."""

    created: list[tuple[str, list[str]]] = field(default_factory=list)
    """(pipeline_code, [version_name, ...]) for each pipeline created on target."""

    skipped: list[str] = field(default_factory=list)
    """Pipeline codes that already existed on target or could not be copied."""

    failed: list[str] = field(default_factory=list)
    """Pipeline codes whose creation failed; user must handle manually."""

    warnings: list[str] = field(default_factory=list)
    """Human-readable warnings to print in the summary."""


@dataclass
class DatasetsResult:
    """What the datasets copier did, for the summary."""

    created: list[tuple[str, list[str]]] = field(default_factory=list)
    """(dataset_slug, [version_name, ...]) for each dataset created on target."""

    skipped: list[str] = field(default_factory=list)
    """Dataset slugs that already existed on target."""

    failed: list[str] = field(default_factory=list)
    """Dataset slugs whose copy failed; user must handle manually."""

    files_copied: int = 0
    bytes_copied: int = 0

    warnings: list[str] = field(default_factory=list)
    """Human-readable warnings to print in the summary."""


@dataclass
class WebappsResult:
    """What the web apps copier did, for the summary."""

    created: list[str] = field(default_factory=list)
    """Slugs of the web apps created on target."""

    skipped: list[str] = field(default_factory=list)
    """Web app slugs that already existed on target or cannot be copied (Superset)."""

    failed: list[str] = field(default_factory=list)
    """Web app slugs whose copy failed; user must handle manually."""

    warnings: list[str] = field(default_factory=list)
    """Human-readable warnings to print in the summary."""

    notes: list[str] = field(default_factory=list)
    """Settings that are never copied: worth knowing, but not a problem to act on."""


@dataclass
class TemplatesResult:
    """What a template copy run did, for the summary.

    Template copy is a server-wide flow (not a per-workspace
    :class:`CopyResult` resource), so it carries its own aggregate and is
    rendered by :func:`format_templates_summary`.
    """

    created: list[str] = field(default_factory=list)
    """Names of templates newly created on target (didn't exist before)."""

    versions_added: list[tuple[str, list[int]]] = field(default_factory=list)
    """(template_name, [versionNumber, ...]) for versions added this run."""

    skipped_unchanged: list[str] = field(default_factory=list)
    """Names of templates that were already fully present on target."""

    warnings: list[str] = field(default_factory=list)
    """Human-readable warnings to print in the summary."""

    started_at: datetime | None = None
    finished_at: datetime | None = None


@dataclass
class CopyResult:
    """Aggregate of a single workspace copy run.

    Copiers attach their per-resource result here and append run-wide warnings
    (e.g. a deselected dependency) via :meth:`warn`.
    """

    workspace_name: str | None = None
    workspace_slug: str | None = None
    files: FilesResult | None = None
    database: DatabaseResult | None = None
    connections: ConnectionsResult | None = None
    pipelines: PipelinesResult | None = None
    datasets: DatasetsResult | None = None
    webapps: WebappsResult | None = None
    warnings: list[str] = field(default_factory=list)

    started_at: datetime | None = None
    finished_at: datetime | None = None

    def warn(self, message: str) -> None:
        self.warnings.append(message)

    def step_status(self, name: str) -> str:
        """Outcome of the copier ``name`` once it has run, as a step status."""
        resource = getattr(self, name, None)
        if isinstance(resource, DatabaseResult):
            if resource.failed:
                return StepStatus.FAILED
            return (
                StepStatus.SUCCESS_WITH_WARNINGS
                if resource.skipped
                else StepStatus.SUCCESS
            )
        if resource is None or not hasattr(resource, "failed"):
            return StepStatus.SUCCESS
        if resource.failed:
            return StepStatus.SUCCESS_WITH_ERRORS
        if getattr(resource, "warnings", None):
            return StepStatus.SUCCESS_WITH_WARNINGS
        return StepStatus.SUCCESS

    def all_warnings(self) -> list[str]:
        """Every warning of the run, for the user to act on once it is over.

        Failures that the copiers only logged are added, counted rather than
        listed for files, which can fail by the thousand.
        """
        warnings = list(self.warnings)
        if self.files and self.files.failed:
            warnings.append(
                f"{len(self.files.failed)} file(s) could not be copied — see the "
                "logs for the list."
            )
        if self.database and (self.database.skipped or self.database.failed):
            warnings.append(
                f"The database was not copied: {self.database.skipped or self.database.failed}"
            )
        if self.connections:
            warnings.extend(self.connections.warnings)
            warnings.extend(
                f"connection '{slug}' could not be created — handle manually."
                for slug in self.connections.failed
            )
        for resource in (self.pipelines, self.datasets, self.webapps):
            if resource:
                warnings.extend(resource.warnings)
        return warnings

    @property
    def has_failures(self) -> bool:
        """Whether any resource could not be copied and needs manual handling."""
        return any(
            resource is not None and resource.failed
            for resource in (
                self.files,
                self.database,
                self.connections,
                self.pipelines,
                self.datasets,
                self.webapps,
            )
        )


def _format_run_window(
    started_at: datetime | None, finished_at: datetime | None
) -> list[str]:
    """Render the "started / finished" header lines, if the run was timed."""
    if started_at is None or finished_at is None:
        return []
    return [
        f"Started:  {started_at.strftime(TIMESTAMP_FORMAT)}",
        f"Finished: {finished_at.strftime(TIMESTAMP_FORMAT)}",
    ]


def format_summary(result: CopyResult) -> str:
    """Render a human-readable summary of a copy run."""
    lines: list[str] = ["=== Copy summary ==="]
    lines.append(
        f"Workspace: {result.workspace_name!r} -> slug '{result.workspace_slug}'"
    )
    lines.extend(_format_run_window(result.started_at, result.finished_at))

    if result.files is not None:
        total_bytes = sum(b for _, b in result.files.copied)
        lines.append(
            f"Files copied: {len(result.files.copied)} ({format_bytes(total_bytes)})"
        )
        if result.files.skipped:
            lines.append(
                f"Files skipped (already on target, same size): {result.files.skipped}"
            )
        if result.files.failed:
            lines.append(
                f"Files that could NOT be copied "
                f"({len(result.files.failed)} — handle manually):"
            )
            lines.extend(
                f"  * {path}: {reason}" for path, reason in result.files.failed
            )

    if result.database is not None:
        database = result.database
        if database.copied:
            lines.append("Database: copied")
        elif database.failed:
            lines.append(
                f"Database could NOT be copied (handle manually): {database.failed}"
            )
        elif database.skipped:
            lines.append(f"Database skipped: {database.skipped}")

    if result.connections is not None:
        conns = result.connections
        lines.append(f"Connections created: {len(conns.created)}")
        lines.extend(f"  * {slug} ({n} field(s))" for slug, n in conns.created)
        if conns.skipped:
            lines.append(f"Connections skipped (already existed): {len(conns.skipped)}")
            lines.extend(f"  * {slug}" for slug in conns.skipped)
        if conns.failed:
            lines.append(
                f"Connections that could NOT be copied "
                f"({len(conns.failed)} — handle manually):"
            )
            lines.extend(f"  * {slug}" for slug in conns.failed)
        if conns.warnings:
            lines.append("Connection warnings:")
            lines.extend(f"  - {w}" for w in conns.warnings)

    if result.pipelines is not None:
        pipes = result.pipelines
        lines.append(f"Pipelines created: {len(pipes.created)}")
        for code, vnames in pipes.created:
            lines.append(f"  * {code}")
            lines.extend(f"      - {vn}" for vn in vnames)
        if pipes.skipped:
            lines.append(f"Pipelines skipped (already existed): {len(pipes.skipped)}")
            lines.extend(f"  * {code}" for code in pipes.skipped)
        if pipes.failed:
            lines.append(
                f"Pipelines that could NOT be copied "
                f"({len(pipes.failed)} — handle manually):"
            )
            lines.extend(f"  * {code}" for code in pipes.failed)
        if pipes.warnings:
            lines.append("Pipeline warnings:")
            lines.extend(f"  - {w}" for w in pipes.warnings)

    if result.datasets is not None:
        datasets = result.datasets
        lines.append(
            f"Datasets created: {len(datasets.created)} "
            f"({datasets.files_copied} file(s), {datasets.bytes_copied} bytes)"
        )
        for slug, vnames in datasets.created:
            lines.append(f"  * {slug}")
            lines.extend(f"      - {vn}" for vn in vnames)
        if datasets.skipped:
            lines.append(f"Datasets skipped (already existed): {len(datasets.skipped)}")
            lines.extend(f"  * {slug}" for slug in datasets.skipped)
        if datasets.failed:
            lines.append(
                f"Datasets that could NOT be copied "
                f"({len(datasets.failed)} — handle manually):"
            )
            lines.extend(f"  * {slug}" for slug in datasets.failed)
        if datasets.warnings:
            lines.append("Dataset warnings:")
            lines.extend(f"  - {w}" for w in datasets.warnings)

    if result.webapps is not None:
        webapps = result.webapps
        lines.append(f"Web apps created: {len(webapps.created)}")
        lines.extend(f"  * {slug}" for slug in webapps.created)
        if webapps.skipped:
            lines.append(f"Web apps skipped: {len(webapps.skipped)}")
            lines.extend(f"  * {slug}" for slug in webapps.skipped)
        if webapps.failed:
            lines.append(
                f"Web apps that could NOT be copied "
                f"({len(webapps.failed)} — handle manually):"
            )
            lines.extend(f"  * {slug}" for slug in webapps.failed)
        if webapps.warnings:
            lines.append("Web app warnings:")
            lines.extend(f"  - {w}" for w in webapps.warnings)
        if webapps.notes:
            lines.append("Web app notes:")
            lines.extend(f"  - {n}" for n in webapps.notes)

    if result.warnings:
        lines.append("Warnings:")
        lines.extend(f"  - {w}" for w in result.warnings)

    return "\n".join(lines)


def format_templates_summary(result: TemplatesResult) -> str:
    """Render a human-readable summary of a template copy run."""
    lines: list[str] = ["=== Template copy summary ==="]
    lines.extend(_format_run_window(result.started_at, result.finished_at))
    lines.append(f"Templates created on target: {len(result.created)}")
    lines.extend(f"  * {name}" for name in result.created)

    if result.versions_added:
        total = sum(len(nums) for _, nums in result.versions_added)
        lines.append(f"Template versions added: {total}")
        for name, nums in result.versions_added:
            nums_str = ", ".join(f"v{n}" for n in nums)
            lines.append(f"  * {name}: {nums_str}")

    if result.skipped_unchanged:
        lines.append(
            f"Templates already up to date (skipped): {len(result.skipped_unchanged)}"
        )
        lines.extend(f"  * {name}" for name in result.skipped_unchanged)

    if result.warnings:
        lines.append("Warnings:")
        lines.extend(f"  - {w}" for w in result.warnings)

    return "\n".join(lines)
