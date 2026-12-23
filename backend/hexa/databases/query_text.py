"""Preparation of the SQL text submitted by clients, before it reaches PostgreSQL."""

import enum
import re
import unicodedata
from dataclasses import dataclass, replace
from typing import Protocol

import regex
import sqlparse
from psycopg2 import sql
from psycopg2.sql import Composable
from sqlparse import tokens
from sqlparse.lexer import Lexer
from sqlparse.sql import Statement, Token


class MultipleStatementsError(Exception):
    """Raised when more than one SQL statement is submitted for execution."""


class UnsafePlaceholderError(Exception):
    """Raised when a placeholder sits inside a literal, identifier or comment."""


class OrderByDirectionEnum(enum.Enum):
    ASC = "ASC"
    DESC = "DESC"


# PostgreSQL's lexer accepts these five characters as whitespace and nothing
# else. Every other blank -- non-breaking space, ideographic space, vertical
# tab, ... -- is a syntax error reported at a character the user cannot see,
# and SQL pasted from a chat, a document or a PDF is full of them.
_POSTGRES_WHITESPACE = " \t\n\r\f"

# Whitespace PostgreSQL rejects, plus every non-ASCII character (a cheap filter
# that lets the substitution callback run only where something may be wrong;
# legitimate non-ASCII, e.g. an accented identifier, is returned unchanged).
_SUSPICIOUS_CHARACTER = re.compile(rf"[^\S{_POSTGRES_WHITESPACE}]|[^\x00-\x7f]")

# Literals, quoted identifiers and comments are left verbatim: PostgreSQL
# accepts any character there, so an exotic space is part of the data.
#
# This tuple is also what keeps ``PreparedQuery`` safe: every construct that can
# swallow a semicolon (string, dollar-quoted body, comment) is one of these, so
# cleaning cannot break out of one and expose a statement separator that was not
# there before. Widening it demands a second look at the statement count.
_VERBATIM_TOKEN_TYPES = (tokens.Literal, tokens.Comment)


def _substitute(match: re.Match) -> str:
    character = match.group()
    if unicodedata.category(character) == "Cf":
        # Zero-width and other formatting characters (ZWSP, BOM, soft hyphen,
        # bidi marks): they separate nothing, so dropping them restores the
        # statement the user believes they wrote.
        return ""
    return " " if character.isspace() else character


def _clean(text: str) -> str:
    return _SUSPICIOUS_CHARACTER.sub(_substitute, text)


def _is_verbatim(token_type) -> bool:
    return any(token_type in group for group in _VERBATIM_TOKEN_TYPES)


# PostgreSQL's own quoting rules, which sqlparse gets wrong in several places: a
# string or comment that ends earlier than sqlparse thinks can hide a statement.
# See https://www.postgresql.org/docs/current/sql-syntax-lexical.html. They assume
# standard_conforming_strings = on, which the executing side pins.
#
# An unterminated construct runs to the end of the text (\Z), and the possessive
# quantifiers (*+, ++) keep matching fast on hostile input.
_LINE_COMMENT = r"--[^\n\r]*+"
# Block comments nest, hence the recursion.
_BLOCK_COMMENT = r"(?P<block>/\*(?:(?&block)|(?!\*/).)*+(?:\*/|\Z))"
# Backslash escapes only exist in E'...' strings. One continued on another line
# keeps them, even though its next part starts with a bare quote.
_STRING_GAP = rf"(?:[ \t\n\r\f\v]|{_LINE_COMMENT}[\n\r])*+"
_ESCAPE_STRING = rf"E(?:'(?:[^'\\]|\\.|'')*+(?:'|\Z){_STRING_GAP})++"
_STRING = r"'(?:[^']|'')*+(?:'|\Z)"
_QUOTED_IDENTIFIER = r'"(?:[^"]|"")*+(?:"|\Z)'
_LETTER = r"A-Z_\x80-\U0010ffff"
_DOLLAR_STRING = rf"(?P<tag>\$(?:[{_LETTER}][{_LETTER}0-9]*+)?\$).*?(?:(?P=tag)|\Z)"
# Names are matched only to skip them: the E of `nameE'...'` opens nothing.
_NAME = rf"[{_LETTER}][{_LETTER}0-9$]*+"

_QUOTED_OR_COMMENT = regex.compile(
    rf"(?P<comment>{_LINE_COMMENT}|{_BLOCK_COMMENT})"
    rf"|(?P<quoted>{_ESCAPE_STRING}|{_STRING}|{_QUOTED_IDENTIFIER}|{_DOLLAR_STRING})"
    rf"|{_NAME}",
    regex.DOTALL | regex.IGNORECASE,
)


def _code_only(text: str) -> str:
    """``text`` as PostgreSQL reads it, with comments and quoted content blanked."""

    def blank(match) -> str:
        if match["comment"]:
            return " "
        return "''" if match["quoted"] else match.group()

    return _QUOTED_OR_COMMENT.sub(blank, text)


def _count_statements(text: str) -> int:
    """Count the ``;``-separated statements, ignoring those without any code."""
    return sum(bool(part.strip()) for part in _code_only(text).split(";"))


def sanitize_sql(text: str) -> str:
    """Replace the blanks PostgreSQL cannot parse and drop invisible characters.

    Applies to the whole text, whatever number of statements it holds, and leaves
    literals, quoted identifiers and comments verbatim. Cleaning is idempotent,
    so it can be applied wherever SQL enters the system.
    """
    # Nothing to clean is the common case, and answering it doesn't need sqlparse.
    if not _SUSPICIOUS_CHARACTER.search(text):
        return text
    # Lexing rather than parsing: token types are all the verbatim regions need,
    # and the grouping pass -- the expensive half of a parse -- would add nothing.
    # It also keeps every character, where parsing drops text it reads as no
    # statement at all (a lone exotic blank came back empty).
    lexed = list(Lexer.get_default_instance().get_tokens(text))
    if "".join(value for _, value in lexed) != text:
        # sqlparse is third-party and pinned: should a version ever stop
        # round-tripping its input, clean the text as a whole rather than store
        # or run a statement with pieces missing. Literals pay the price of being
        # cleaned too, which beats losing them.
        return _clean(text)
    return "".join(
        value if _is_verbatim(ttype) else _clean(value) for ttype, value in lexed
    )


# sqlparse wraps some openings (VALUES, a parenthesised query) in a group whose
# own first token holds the keyword, one or two levels down.
# Added a depth limit just in case.
_MAX_OPENING_DEPTH = 8


def _first_keyword(statement: Statement) -> str | None:
    token = statement.token_first(skip_cm=True)
    for _ in range(_MAX_OPENING_DEPTH):
        if token is None or not token.is_group:
            break
        token = token.token_first(skip_cm=True)
    if token is None or token.is_group:
        return None
    return token.normalized.upper()


def _starts_with_explain(statement: Statement) -> bool:
    return _first_keyword(statement) == "EXPLAIN"


# The openings that can stand inside `SELECT * FROM (...) AS q`. Everything else
# (EXPLAIN, SHOW, DO, ...) is a syntax error in a subquery.
_WRAPPABLE_KEYWORDS = frozenset({"SELECT", "WITH", "TABLE", "VALUES"})


def _is_wrappable(statement: Statement) -> bool:
    return _first_keyword(statement) in _WRAPPABLE_KEYWORDS


def _is_blank(token: Token) -> bool:
    return token.is_whitespace or token.ttype in tokens.Comment


def _is_comment_only(statement: Statement) -> bool:
    """Whether ``statement`` holds nothing but comments, blanks and ``;``.

    sqlparse splits on every ``;``, so a commented-out query after the real one
    (``SELECT 1; -- SELECT 2;``) comes back as a statement of its own. PostgreSQL
    has nothing to execute there, so it must not count as a second statement.
    """
    return all(
        _is_blank(token) or (token.ttype is tokens.Punctuation and token.value == ";")
        for token in statement.flatten()
    )


def _without_trailing_separator(statement: Statement) -> str:
    """The statement's text with its trailing ``;`` removed.

    The separator is a syntax error once the text is wrapped in a subquery. Only
    whitespace and comments may follow it; anything else and the text is left as
    it is, since it is then not a trailing separator.
    """
    parts = list(statement.tokens)
    for index in range(len(parts) - 1, -1, -1):
        token = parts[index]
        if _is_blank(token):
            continue
        if token.ttype is tokens.Punctuation and token.value == ";":
            del parts[index]
        break
    return "".join(token.value for token in parts)


@dataclass(frozen=True)
class PreparedQuery:
    """A single SQL statement, cleaned of characters PostgreSQL cannot parse.

    ``params`` carries psycopg2's paramstyle contract: ``None`` means ``sql`` is
    raw text to be executed without parameters, a list means ``sql`` is already
    in paramstyle (literal ``%`` doubled, ``%s`` where each value goes). psycopg2
    ``%``-formats a statement whenever it receives parameters, an empty list
    included, so the two must never be mixed.
    """

    sql: str | Composable
    is_explain: bool
    is_wrappable: bool = False
    body: str = ""
    params: list | None = None

    @classmethod
    def from_text(cls, text: str) -> "PreparedQuery":
        """Clean ``text``, then reject input that holds more than one statement.

        Cleaning comes first so that the count, and the EXPLAIN detection with it,
        are established on the exact string PostgreSQL will receive: a verdict
        reached on the raw text would describe a string that is never executed.

        Rejecting stacked statements is load-bearing for the executeSQL endpoint
        (see the tests): it is what prevents a ``SET statement_timeout = 0``
        from being run before the query. The text must hold a single statement both
        for sqlparse and by PostgreSQL's quoting rules.
        """
        sql_text = sanitize_sql(text)
        statements = [s for s in sqlparse.parse(sql_text) if not _is_comment_only(s)]
        if len(statements) > 1 or _count_statements(sql_text) > 1:
            raise MultipleStatementsError(
                "Only a single SQL statement can be executed."
            )
        if not statements:
            return cls(sql=sql_text, is_explain=False)
        statement = statements[0]
        return cls(
            sql=sql_text,
            is_explain=_starts_with_explain(statement),
            is_wrappable=_is_wrappable(statement),
            body=_without_trailing_separator(statement),
        )

    def _inner(self) -> tuple[Composable, list]:
        """The statement as a subquery body, in paramstyle, with its values."""
        if not self.is_wrappable:
            raise ValueError("This statement cannot be wrapped in a subquery.")
        if self.params is None:
            # Raw text: a literal % (a LIKE pattern, say) would be read as a
            # placeholder once the wrapper adds parameters.
            return sql.SQL(self.body.replace("%", "%%")), []
        return sql.SQL(self.body), list(self.params)


@dataclass(frozen=True)
class OrderBy:
    """One sort key: a column, referenced by name."""

    column: str
    direction: OrderByDirectionEnum = OrderByDirectionEnum.ASC

    def reversed(self) -> "OrderBy":
        """The same key in the opposite direction, for a page read backwards."""
        direction = (
            OrderByDirectionEnum.DESC
            if self.direction is OrderByDirectionEnum.ASC
            else OrderByDirectionEnum.ASC
        )
        return replace(self, direction=direction)

    def _target(self) -> Composable:
        return sql.Identifier(self.column)

    def _clause(self) -> Composable:
        return sql.SQL("{} {}").format(self._target(), sql.SQL(self.direction.value))

    def _comparison(self) -> Composable:
        operator = ">" if self.direction is OrderByDirectionEnum.ASC else "<"
        return sql.SQL("{} {} {}").format(
            self._target(), sql.SQL(operator), sql.Placeholder()
        )


# A newline on each side of the inner text: a trailing line comment would
# otherwise swallow the closing parenthesis.
_SUBQUERY = sql.SQL("SELECT * FROM (\n{inner}\n) AS q")
_COUNT = sql.SQL("SELECT COUNT(*) FROM (\n{inner}\n) AS q")


def _keyset_predicate(order_by: list[OrderBy], keyset: list) -> tuple[Composable, list]:
    """``(a > %s) OR (a = %s AND b < %s) ...`` for a mixed-direction sort key.

    Returns the predicate and the values for its placeholders: the sort-key
    values, repeated per branch.
    """
    branches = []
    params = []
    for index, key in enumerate(order_by):
        equalities = [
            sql.SQL("{} = {}").format(previous._target(), sql.Placeholder())
            for previous in order_by[:index]
        ]
        branches.append(
            sql.SQL("({})").format(
                sql.SQL(" AND ").join([*equalities, key._comparison()])
            )
        )
        params.extend(keyset[: index + 1])
    return sql.SQL(" OR ").join(branches), params


def _wrap(
    prepared: PreparedQuery,
    order_by: list[OrderBy],
    per_page: int,
    predicate: Composable | None,
    predicate_params: list,
) -> tuple[list[Composable], list]:
    """The subquery, an optional WHERE, the ORDER BY and the LIMIT, plus their values.

    The LIMIT is ``per_page + 1`` so that the executing side, which fetches
    ``max_rows + 1`` to detect a further page, sees exactly the rows the database
    was asked for. The wrapper's values are appended after the ones ``prepared``
    carries, so a templated statement keeps its placeholders bound in order.
    """
    if per_page < 1:
        raise ValueError("per_page must be at least 1.")
    inner, params = prepared._inner()
    parts = [_SUBQUERY.format(inner=inner)]
    if predicate is not None:
        parts.append(sql.SQL(" WHERE {}").format(predicate))
        params.extend(predicate_params)
    if order_by:
        parts.append(
            sql.SQL(" ORDER BY {}").format(
                sql.SQL(", ").join(key._clause() for key in order_by)
            )
        )
    parts.append(sql.SQL(" LIMIT {}").format(sql.Placeholder()))
    params.append(per_page + 1)
    return parts, params


def _wrapped(prepared: PreparedQuery, parts: list[Composable], params: list):
    return replace(
        prepared,
        sql=sql.Composed(parts),
        is_explain=False,
        is_wrappable=False,
        body="",
        params=params,
    )


def paginate_offset(
    prepared: PreparedQuery,
    *,
    order_by: list[OrderBy] | None,
    per_page: int,
    offset: int = 0,
) -> PreparedQuery:
    """Wrap ``prepared`` as ``[ORDER BY ...] LIMIT %s OFFSET %s``."""
    parts, params = _wrap(prepared, order_by or [], per_page, None, [])
    parts.append(sql.SQL(" OFFSET {}").format(sql.Placeholder()))
    params.append(offset)
    return _wrapped(prepared, parts, params)


def paginate_cursor(
    prepared: PreparedQuery,
    *,
    order_by: list[OrderBy],
    per_page: int,
    keyset: list,
    before: bool = False,
) -> PreparedQuery:
    """Wrap ``prepared`` as ``WHERE <keyset> ORDER BY ... LIMIT %s``.

    ``keyset`` holds the sort-key values of the row to page from, one per
    ``order_by`` entry: the last row of the previous page, or with ``before``
    the first row of the next one. A ``before`` page is read against the
    reversed ordering, so that the LIMIT keeps the rows nearest the keyset; the
    caller reverses the rows back into ``order_by`` order.
    """
    if not order_by:
        raise ValueError("A keyset needs an order_by.")
    if len(keyset) != len(order_by):
        raise ValueError("A keyset holds one value per order_by entry.")
    if before:
        order_by = [key.reversed() for key in order_by]
    predicate, predicate_params = _keyset_predicate(order_by, keyset)
    parts, params = _wrap(prepared, order_by, per_page, predicate, predicate_params)
    return _wrapped(prepared, parts, params)


def count_statement(prepared: PreparedQuery) -> PreparedQuery:
    """``SELECT COUNT(*)`` over ``prepared``, for a total row count."""
    inner, params = prepared._inner()
    return replace(
        prepared,
        sql=_COUNT.format(inner=inner),
        is_explain=False,
        is_wrappable=False,
        body="",
        params=params,
    )


class RenderedTemplate(Protocol):
    """What ``to_psycopg2`` reads from a rendered query template.

    Structural rather than imported: ``hexa.data_studio.templating.RenderedQuery``
    is the producer, and this module sits below ``data_studio``.
    """

    @property
    def sql(self) -> str:
        ...

    @property
    def params(self) -> list:
        ...

    @property
    def token(self) -> str:
        ...


def _reject_verbatim_placeholders(text: str, token: str) -> None:
    # psycopg2 interpolates values client-side, so a placeholder inside a
    # string, dollar-quoted body, quoted identifier or comment lets a value
    # close that region and append statements -- after ``from_text`` counted
    # them. Refusing the placeholder is the only safe answer: quoting cannot
    # protect text that is already inside a quoted region.
    #
    # Each placeholder is read as the string it will become: it must stand on its own,
    # not extend an E'...' string, where a backslash could escape the closing quote.
    bound = f"'{token}'"
    strings = [
        match["quoted"] or ""
        for match in _QUOTED_OR_COMMENT.finditer(text.replace(token, bound))
    ]
    standalone = sum(s.count(bound) for s in strings if not s.replace(bound, ""))
    if standalone != text.count(token):
        raise UnsafePlaceholderError(
            "A parameter cannot be placed inside a string literal, a quoted"
            " identifier or a comment; write WHERE name = {{ q }} rather"
            " than WHERE name = '{{ q }}'."
        )


def to_psycopg2(rendered: RenderedTemplate) -> PreparedQuery:
    """Convert a rendered query template into a `PreparedQuery` for psycopg2 execution.

    Replaces template placeholder tokens with psycopg2 `%s` placeholders and
    escapes literal `%` characters to `%%` for psycopg2 string formatting.
    Validates that the rendered text contains only a single statement and that
    no placeholder sits inside a literal, quoted identifier or comment.
    """
    prepared = PreparedQuery.from_text(rendered.sql)
    if not rendered.params:
        return prepared
    _reject_verbatim_placeholders(prepared.sql, rendered.token)

    def convert(text: str) -> str:
        # Escape literal '%' characters before replacing tokens with '%s' to avoid double-escaping placeholders.
        return text.replace("%", "%%").replace(rendered.token, "%s")

    return replace(
        prepared,
        sql=convert(prepared.sql),
        body=convert(prepared.body),
        params=list(rendered.params),
    )
