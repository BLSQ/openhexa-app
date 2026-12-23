from contextlib import closing
from datetime import datetime
from unittest import mock

from psycopg2 import sql
from psycopg2.errors import (
    InsufficientPrivilege,
    QueryCanceled,
    UndefinedTable,
)
from psycopg2.errors import (
    SyntaxError as PgSyntaxError,
)
from psycopg2.extras import DictRow

from hexa.core.test import TestCase
from hexa.databases.query_text import (
    MultipleStatementsError,
    OrderBy,
    PreparedQuery,
    paginate_offset,
)
from hexa.databases.tests.helpers import seed_demo_table
from hexa.databases.utils import (
    OrderByDirectionEnum,
    TableNotFound,
    TableRowsPage,
    count_database_rows,
    delete_table,
    execute_database_query,
    get_database_definition,
    get_database_definition_page,
    get_full_database_definition,
    get_row_count,
    get_table_definition,
    get_table_rows,
    get_workspace_database_ro_connection,
    stream_database_query,
    validate_query,
)
from hexa.plugins.connector_postgresql.models import Database
from hexa.user_management.models import User
from hexa.workspaces.tests.testutils import create_workspace


class DictRowMock:
    def __init__(self, my_dict):
        # we need to set these 2 attributes so that
        # it auto populates our indexes
        self.index = {key: i for i, key in enumerate(my_dict)}
        self.description = my_dict


def dictrow_from_dict(my_dict):
    # this is just a little helper function
    # so you don't always need to go through
    # the steps to recreate a DictRow
    fake_cursor = DictRowMock(my_dict)

    dict_row = DictRow(fake_cursor)

    for k, v in my_dict.items():
        dict_row[k] = v

    return dict_row


class GetRowCountTest(TestCase):
    def test_small_table_uses_accurate_count(self):
        cursor = mock.MagicMock()
        cursor.fetchone.return_value = {"row_count": 42}

        result = get_row_count(cursor, "my_table", reltuples=100)

        self.assertEqual(42, result)
        cursor.execute.assert_called_once()

    def test_large_table_uses_estimate(self):
        cursor = mock.MagicMock()

        result = get_row_count(cursor, "my_table", reltuples=500_000)

        self.assertEqual(500_000, result)
        cursor.execute.assert_not_called()

    def test_unanalyzed_small_table_uses_accurate_count(self):
        cursor = mock.MagicMock()
        cursor.fetchone.side_effect = [
            {"QUERY PLAN": [{"Plan": {"Plan Rows": 50}}]},
            {"row_count": 55},
        ]

        result = get_row_count(cursor, "my_table", reltuples=-1)

        self.assertEqual(55, result)
        self.assertEqual(2, cursor.execute.call_count)

    def test_unanalyzed_large_table_uses_estimate(self):
        cursor = mock.MagicMock()
        cursor.fetchone.return_value = {"QUERY PLAN": [{"Plan": {"Plan Rows": 50_000}}]}

        result = get_row_count(cursor, "my_table", reltuples=-1)

        self.assertEqual(50_000, result)
        self.assertEqual(1, cursor.execute.call_count)


class DatabaseUtilsTest(TestCase):
    USER_SABRINA = None

    @classmethod
    def setUpTestData(cls):
        cls.USER_SUPERUSER = User.objects.create_user(
            "superuser@bluesquarehub.com", "superuserpassword", is_superuser=True
        )

        cls.DB1 = Database.objects.create(
            hostname="host", username="user", password="pwd", database="db1"
        )
        cls.USER_SABRINA = User.objects.create_user(
            "sabrina@bluesquarehub.com", "standardpassword"
        )

        cls.WORKSPACE = create_workspace(
            cls.USER_SUPERUSER,
            name="Test Workspace",
            description="Test workspace",
            countries=[],
            provision_db_on=cls,
        )

    @mock.patch("psycopg2.connect")
    def test_get_database_tables_empty(self, mock_connect):
        mock_context_object = mock_connect.return_value
        cursor = mock_context_object.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value = []

        result = get_database_definition(self.WORKSPACE)
        self.assertEqual(0, len(result))

    @mock.patch("psycopg2.connect")
    def test_get_database_tables(self, mock_connect):
        table_name = "database_tutorial"
        row_count = 2
        table = {"name": table_name, "columns": [], "count": row_count}

        mock_context_object = mock_connect.return_value
        cursor = mock_context_object.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value = [table]
        cursor.fetchone.return_value = {"row_count": 2}
        result = get_database_definition(self.WORKSPACE)

        self.assertEqual(1, len(result))
        self.assertEqual(table_name, result[0]["name"])

    def test_get_database_definition_page(self):
        seed_demo_table(self.WORKSPACE, [(1, "a")])
        seed_demo_table(self.WORKSPACE, [(1, "a"), (2, "b")], table_name="demo_2")

        result = get_database_definition_page(self.WORKSPACE, page=2, per_page=1)

        self.assertEqual(2, result["page_number"])
        self.assertEqual(2, result["total_pages"])
        self.assertEqual(2, result["total_items"])
        self.assertEqual(
            [{"workspace": self.WORKSPACE, "name": "demo_2", "count": 2}],
            result["items"],
        )

    def test_get_database_definition_page_out_of_range(self):
        seed_demo_table(self.WORKSPACE, [(1, "a")])

        result = get_database_definition_page(self.WORKSPACE, page=10, per_page=15)

        self.assertEqual([], result["items"])
        self.assertGreaterEqual(result["total_items"], 1)

    def test_get_database_definition_page_clamps_arguments(self):
        seed_demo_table(self.WORKSPACE, [(1, "a")])

        # Zero, negative or null page/per_page must not reach LIMIT/OFFSET
        for page, per_page in [(0, 0), (-1, -5), (None, None)]:
            result = get_database_definition_page(
                self.WORKSPACE, page=page, per_page=per_page
            )
            self.assertEqual(1, result["page_number"])
            self.assertEqual(1, len(result["items"]))

    def test_get_database_definition_page_with_columns(self):
        seed_demo_table(self.WORKSPACE, [(1, "a")])

        result = get_database_definition_page(
            self.WORKSPACE, with_columns=True, with_counts=False
        )

        demo = next(item for item in result["items"] if item["name"] == "demo")
        self.assertEqual(
            [{"name": "id", "type": "integer"}, {"name": "label", "type": "text"}],
            demo["columns"],
        )
        # Row counts are skipped when not requested.
        self.assertIsNone(demo["count"])

    def test_get_database_definition_page_with_columns_and_counts(self):
        seed_demo_table(self.WORKSPACE, [(1, "a"), (2, "b")])

        result = get_database_definition_page(
            self.WORKSPACE, with_columns=True, with_counts=True
        )

        demo = next(item for item in result["items"] if item["name"] == "demo")
        self.assertEqual(2, demo["count"])
        self.assertEqual(
            ["id", "label"], [column["name"] for column in demo["columns"]]
        )

    @mock.patch("psycopg2.connect")
    def test_get_table_definition(self, mock_connect):
        table_name = "database_tutorial"
        row_count = 2
        schema = {"name": "id", "type": "int"}
        table = {
            "name": table_name,
            "columns": [schema],
            "count": row_count,
            "workspace": self.WORKSPACE,
        }

        mock_context_object = mock_connect.return_value
        cursor = mock_context_object.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value = [schema]
        cursor.fetchone.return_value = {"row_count": row_count}

        result = get_table_definition(self.WORKSPACE, table_name)

        self.assertEqual(table, result)

    @mock.patch("psycopg2.connect")
    def test_get_table_definition_not_found(self, mock_get_database_connection):
        table_name = "database_tutorial"

        mock_context_object = mock_get_database_connection.return_value
        cursor = mock_context_object.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value = []

        result = get_table_definition(self.WORKSPACE, table_name)

        self.assertIsNone(result)

    @mock.patch("psycopg2.connect")
    def test_get_paginate_table_rows(self, mock_connect):
        mock_context_object = mock_connect.return_value
        cursor = mock_context_object.cursor.return_value.__enter__.return_value

        items = [{"id": x} for x in range(10)]

        cursor.fetchall.return_value = items

        # Exact number as the page size
        self.assertEqual(
            TableRowsPage(has_previous=False, has_next=False, page=1, items=items),
            get_table_rows(
                self.WORKSPACE,
                "database_tutorial",
                "id",
                OrderByDirectionEnum.ASC,
                1,
                10,
            ),
        )

        # First page; page < items
        self.assertEqual(
            TableRowsPage(has_previous=False, has_next=True, page=1, items=items[0:5]),
            get_table_rows(
                self.WORKSPACE,
                "database_tutorial",
                "id",
                OrderByDirectionEnum.ASC,
                1,
                5,
            ),
        )
        # Second page
        cursor.fetchall.return_value = items[5:]
        self.assertEqual(
            TableRowsPage(has_previous=True, has_next=False, page=2, items=items[5:]),
            get_table_rows(
                self.WORKSPACE,
                "database_tutorial",
                "id",
                OrderByDirectionEnum.ASC,
                2,
                5,
            ),
        )

        # Page in between
        cursor.fetchall.return_value = items[3:7]
        self.assertEqual(
            TableRowsPage(has_previous=True, has_next=True, page=2, items=items[3:6]),
            get_table_rows(
                self.WORKSPACE,
                "database_tutorial",
                "id",
                OrderByDirectionEnum.ASC,
                2,
                3,
            ),
        )

    @mock.patch("psycopg2.connect")
    def test_delete_database_table_not_found(self, mock_connect):
        table_name = "database_tutorial"

        mock_context_object = mock_connect.return_value
        cursor = mock_context_object.cursor.return_value.__enter__.return_value
        cursor.execute.side_effect = UndefinedTable

        with self.assertRaises(TableNotFound):
            delete_table(self.WORKSPACE, table_name)

    @mock.patch("psycopg2.connect")
    def test_delete_database_table(self, mock_connect):
        table_name = "database_tutorial"

        mock_context_object = mock_connect.return_value
        cursor = mock_context_object.cursor.return_value.__enter__.return_value
        cursor.execute.return_value = "DROP TABLE"

        delete_table(self.WORKSPACE, table_name)

    def test_execute_database_query(self):
        seed_demo_table(self.WORKSPACE, [(1, "a"), (2, "b"), (3, "c")])

        result = execute_database_query(
            self.WORKSPACE,
            PreparedQuery.from_text("SELECT id, label FROM demo ORDER BY id"),
        )

        self.assertIsInstance(result.pop("duration_ms"), int)
        self.assertEqual(
            {
                "columns": ["id", "label"],
                "rows": [
                    {"id": 1, "label": "a"},
                    {"id": 2, "label": "b"},
                    {"id": 3, "label": "c"},
                ],
                "row_count": 3,
                "truncated": False,
                "first_row": {"id": 1, "label": "a"},
                "last_row": {"id": 3, "label": "c"},
            },
            result,
        )

    def test_execute_database_query_keeps_the_last_row_as_fetched(self):
        # The JSON form of a timestamp stops at milliseconds; the fetched row
        # keeps the microseconds a keyset cursor needs.
        result = execute_database_query(
            self.WORKSPACE,
            PreparedQuery.from_text(
                "SELECT TIMESTAMP '2024-01-01 10:00:00.123456' AS at"
            ),
        )

        self.assertEqual([{"at": "2024-01-01T10:00:00.123"}], result["rows"])
        self.assertEqual(
            {"at": datetime(2024, 1, 1, 10, 0, 0, 123456)}, result["last_row"]
        )

    def test_execute_database_query_truncates_to_max_rows(self):
        seed_demo_table(self.WORKSPACE, [(1, "a"), (2, "b"), (3, "c")])

        result = execute_database_query(
            self.WORKSPACE,
            PreparedQuery.from_text("SELECT id FROM demo ORDER BY id"),
            max_rows=2,
        )

        self.assertEqual([{"id": 1}, {"id": 2}], result["rows"])
        self.assertEqual(2, result["row_count"])
        self.assertTrue(result["truncated"])

    def test_execute_database_query_defaults_to_50_rows(self):
        result = execute_database_query(
            self.WORKSPACE,
            PreparedQuery.from_text("SELECT generate_series(1, 100) AS id"),
        )

        self.assertEqual(50, result["row_count"])
        self.assertTrue(result["truncated"])

    def test_execute_database_query_caps_at_hard_limit(self):
        with self.settings(WORKSPACE_DATABASE_QUERY_MAX_ROWS=2):
            result = execute_database_query(
                self.WORKSPACE,
                PreparedQuery.from_text("SELECT generate_series(1, 100) AS id"),
                max_rows=1000,
            )

        self.assertEqual(2, result["row_count"])
        self.assertTrue(result["truncated"])

    def test_execute_database_query_clamps_non_positive_max_rows_to_one(self):
        # psycopg2's fetchmany() reads a negative size as "every remaining row",
        # so a negative max_rows must never reach it.
        for max_rows in (0, -1, -2, -100_000):
            with self.subTest(max_rows=max_rows):
                with self.settings(WORKSPACE_DATABASE_QUERY_MAX_ROWS=2):
                    result = execute_database_query(
                        self.WORKSPACE,
                        PreparedQuery.from_text("SELECT generate_series(1, 100) AS id"),
                        max_rows=max_rows,
                    )

                self.assertEqual([{"id": 1}], result["rows"])
                self.assertTrue(result["truncated"])

    def test_execute_database_query_does_not_truncate_explain_plan(self):
        # A tight row cap must not clip an EXPLAIN plan: its multi-line tree
        # comes back whole even though max_rows is smaller than the line count.
        result = execute_database_query(
            self.WORKSPACE,
            PreparedQuery.from_text(
                "EXPLAIN SELECT generate_series(1, 100) AS id ORDER BY id DESC"
            ),
            max_rows=1,
        )

        self.assertEqual(["QUERY PLAN"], result["columns"])
        self.assertFalse(result["truncated"])
        self.assertGreater(result["row_count"], 1)
        plan = "\n".join(row["QUERY PLAN"] for row in result["rows"])
        self.assertIn("Sort", plan)

    def test_execute_database_query_no_result_set(self):
        result = execute_database_query(
            self.WORKSPACE, PreparedQuery.from_text("SET search_path TO public")
        )

        self.assertIsInstance(result.pop("duration_ms"), int)
        self.assertEqual(
            {
                "columns": [],
                "rows": [],
                "row_count": 0,
                "truncated": False,
                "first_row": None,
                "last_row": None,
            },
            result,
        )

    def test_execute_database_query_is_read_only(self):
        seed_demo_table(self.WORKSPACE, [(1, "a")])
        write_statements = [
            "INSERT INTO demo (id, label) VALUES (2, 'b');",
            "UPDATE demo SET label = 'x';",
            "DELETE FROM demo;",
            "DROP TABLE demo;",
            "CREATE TABLE should_not_exist (id int);",
        ]
        for statement in write_statements:
            with self.subTest(statement=statement):
                with self.assertRaises(InsufficientPrivilege):
                    execute_database_query(
                        self.WORKSPACE, PreparedQuery.from_text(statement)
                    )

    def test_execute_database_query_enforces_statement_timeout(self):
        # pg_sleep runs far longer than the timeout, so the statement is cancelled.
        with self.assertRaises(QueryCanceled):
            execute_database_query(
                self.WORKSPACE,
                PreparedQuery.from_text("SELECT pg_sleep(3);"),
                timeout_ms=100,
            )

    def test_execute_database_query_serializes_binary_values(self):
        result = execute_database_query(
            self.WORKSPACE, PreparedQuery.from_text("SELECT 'abc'::bytea AS data")
        )
        self.assertEqual([{"data": "\\x616263"}], result["rows"])

    def test_execute_database_query_binds_the_parameters_of_a_wrapped_statement(self):
        seed_demo_table(self.WORKSPACE, [(1, "a"), (2, "b"), (3, "ca")])
        prepared = paginate_offset(
            PreparedQuery.from_text("SELECT id FROM demo WHERE label LIKE '%a%'"),
            order_by=[OrderBy(column="id", direction=OrderByDirectionEnum.DESC)],
            per_page=1,
        )

        result = execute_database_query(self.WORKSPACE, prepared, max_rows=1)

        self.assertEqual([{"id": 3}], result["rows"])
        self.assertTrue(result["truncated"])

    def test_count_database_rows_honours_the_query_own_limit(self):
        seed_demo_table(self.WORKSPACE, [(1, "a"), (2, "b"), (3, "c")])

        count = count_database_rows(
            self.WORKSPACE, PreparedQuery.from_text("SELECT id FROM demo LIMIT 2;")
        )

        self.assertEqual(2, count)

    def test_count_database_rows_enforces_statement_timeout(self):
        with self.assertRaises(QueryCanceled):
            count_database_rows(
                self.WORKSPACE,
                PreparedQuery.from_text("SELECT pg_sleep(3)"),
                timeout_ms=100,
            )

    def test_execute_database_query_accepts_blanks_postgresql_rejects(self):
        # SQL pasted from a chat or a document carries non-breaking spaces and
        # zero-width characters; PostgreSQL reports them as a syntax error at a
        # character the user cannot see.
        seed_demo_table(self.WORKSPACE, [(1, "a")])

        result = execute_database_query(
            self.WORKSPACE,
            PreparedQuery.from_text(
                "SELECT\u00a0id, label\u200b FROM demo ORDER\u00a0BY id"
            ),
        )

        self.assertEqual([{"id": 1, "label": "a"}], result["rows"])

    def test_execute_database_query_allows_trailing_semicolon(self):
        result = execute_database_query(
            self.WORKSPACE, PreparedQuery.from_text("SELECT 1 AS id;")
        )

        self.assertEqual(1, result["row_count"])
        self.assertEqual([{"id": 1}], result["rows"])

    def test_execute_database_query_timeout_cannot_be_disabled_by_query(self):
        """The per-call timeout cannot be disabled from within the query.

        The timeout is the only thing bounding how long a single (possibly
        AI-generated and untrusted) query can run. statement_timeout is a USERSET
        GUC, so the read-only role is technically allowed to raise it -- the only
        reason it can't is that PreparedQuery forbids running a SET
        *before* the query. This guards the remaining escape hatch: changing the
        timeout from *within* the single executing statement. PostgreSQL arms the
        timer once at statement start and never re-reads the GUC mid-statement, so
        none of these tricks extends the deadline. If a future change (e.g. running
        in autocommit, or committing between the SET LOCAL and the query) ever broke
        that, these would start hanging instead of cancelling.
        """
        bypass_attempts = [
            # Flip the GUC in the SELECT target list, then sleep in the same statement.
            "SELECT set_config('statement_timeout', '0', false), pg_sleep(3);",
            "SELECT set_config('statement_timeout', '0', true), pg_sleep(3);",
            # Flip it inside an anonymous code block (a single top-level statement).
            "DO $$ BEGIN PERFORM set_config('statement_timeout', '0', false); "
            "PERFORM pg_sleep(3); END $$;",
            "DO $$ BEGIN SET LOCAL statement_timeout = 0; PERFORM pg_sleep(3); END $$;",
        ]
        for statement in bypass_attempts:
            with self.subTest(statement=statement):
                with self.assertRaises(QueryCanceled):
                    execute_database_query(
                        self.WORKSPACE,
                        PreparedQuery.from_text(statement),
                        timeout_ms=100,
                    )

    def _set_ro_role_default(self, clause):
        role = sql.Identifier(self.WORKSPACE.db_ro_username)
        with closing(get_workspace_database_ro_connection(self.WORKSPACE)) as conn:
            with conn, conn.cursor() as cursor:
                cursor.execute(sql.SQL("ALTER ROLE {} " + clause).format(role))

    def test_role_settings_cannot_change_how_strings_are_read(self):
        """A role may alter its own defaults, which would move the closing quotes."""
        self._set_ro_role_default("SET standard_conforming_strings = off")
        self.addCleanup(self._set_ro_role_default, "RESET standard_conforming_strings")
        # Built by hand: sqlparse reads this one the non-standard way and rejects it.
        prepared = PreparedQuery(
            sql=r"SELECT 'a\' || '; SELECT 2 --' AS x", is_explain=False
        )
        result = execute_database_query(self.WORKSPACE, prepared)
        self.assertEqual([{"x": "a\\; SELECT 2 --"}], result["rows"])

    def test_execute_database_query_blocks_filesystem_and_credential_access(self):
        """The read-only role cannot reach the host or other roles' credentials.

        The read-only role is the real security boundary for this endpoint (we
        deliberately rely on Postgres privileges rather than parsing/allowlisting
        the SQL). test_execute_database_query_is_read_only covers writes; this
        covers the higher-impact escalation vectors -- reaching the host
        filesystem, executing OS programs, or reading other roles' credentials.
        If the role provisioning in api.py or a future migration ever granted one
        of these (e.g. pg_read_server_files, pg_execute_server_program), this fails.
        """
        escalation_attempts = [
            "COPY demo TO PROGRAM 'cat';",
            "COPY demo FROM '/etc/passwd';",
            "SELECT pg_read_file('/etc/passwd');",
            "SELECT * FROM pg_authid;",
        ]
        seed_demo_table(self.WORKSPACE, [(1, "a")])
        for statement in escalation_attempts:
            with self.subTest(statement=statement):
                with self.assertRaises(InsufficientPrivilege):
                    execute_database_query(
                        self.WORKSPACE, PreparedQuery.from_text(statement)
                    )

    def test_stream_database_query_returns_every_row(self):
        seed_demo_table(self.WORKSPACE, [(1, "a"), (2, "b"), (3, "c")])

        columns, batches = stream_database_query(
            self.WORKSPACE, "SELECT id, label FROM demo ORDER BY id"
        )

        self.assertEqual(["id", "label"], columns)
        rows = [row for batch in batches for row in batch]
        self.assertEqual(
            [
                {"id": 1, "label": "a"},
                {"id": 2, "label": "b"},
                {"id": 3, "label": "c"},
            ],
            rows,
        )

    def test_stream_database_query_is_not_capped(self):
        # generate_series returns far more rows than the interactive default cap;
        # the stream must yield all of them.
        columns, batches = stream_database_query(
            self.WORKSPACE, "SELECT generate_series(1, 5000) AS id"
        )

        self.assertEqual(["id"], columns)
        self.assertEqual(5000, sum(len(batch) for batch in batches))

    def test_stream_database_query_batches_across_multiple_fetches(self):
        # A batch_size smaller than the result forces several server-side fetches;
        # the rows must come through in order, grouped into batches of that size.
        columns, batches = stream_database_query(
            self.WORKSPACE,
            "SELECT generate_series(1, 5) AS id",
            batch_size=2,
        )

        materialised = list(batches)
        self.assertEqual([2, 2, 1], [len(batch) for batch in materialised])
        self.assertEqual(
            [1, 2, 3, 4, 5],
            [row["id"] for batch in materialised for row in batch],
        )

    def test_stream_database_query_rejects_multiple_statements(self):
        with self.assertRaises(MultipleStatementsError):
            stream_database_query(self.WORKSPACE, "SELECT 1; SELECT 2")

    def test_stream_database_query_closes_connection_when_exhausted(self):
        seed_demo_table(self.WORKSPACE, [(1, "a")])
        real_connection = get_workspace_database_ro_connection(self.WORKSPACE)
        with mock.patch(
            "hexa.databases.utils.get_workspace_database_ro_connection",
            return_value=real_connection,
        ):
            _, rows = stream_database_query(self.WORKSPACE, "SELECT id FROM demo")
            list(rows)

        self.assertTrue(real_connection.closed)

    def test_get_full_database_definition(self):
        seed_demo_table(self.WORKSPACE, [(1, "a")])
        seed_demo_table(self.WORKSPACE, [(1, "a"), (2, "b")], table_name="demo_2")

        result = get_full_database_definition(self.WORKSPACE)

        names = [table["name"] for table in result]
        self.assertIn("demo", names)
        self.assertIn("demo_2", names)
        demo = next(table for table in result if table["name"] == "demo")
        self.assertEqual(
            [{"name": "id", "type": "integer"}, {"name": "label", "type": "text"}],
            demo["columns"],
        )
        # No row counts: computing them would be too expensive for the
        # "inline the whole schema in LLM instructions" use case.
        self.assertNotIn("count", demo)

    def test_validate_query_accepts_valid_query(self):
        seed_demo_table(self.WORKSPACE, [(1, "a")])

        # Does not raise.
        validate_query(self.WORKSPACE, "SELECT id, label FROM demo ORDER BY id")

    def test_validate_query_accepts_an_explain_query(self):
        seed_demo_table(self.WORKSPACE, [(1, "a")])

        # PostgreSQL cannot nest EXPLAIN: prefixing one here would be a syntax error.
        validate_query(self.WORKSPACE, "EXPLAIN (VERBOSE) SELECT id FROM demo")

    def test_validate_query_rejects_unknown_table(self):
        with self.assertRaises(UndefinedTable):
            validate_query(self.WORKSPACE, "SELECT * FROM does_not_exist")

    def test_validate_query_rejects_syntax_error(self):
        with self.assertRaises(PgSyntaxError):
            validate_query(self.WORKSPACE, "SELEC 1")

    def test_validate_query_rejects_multiple_statements(self):
        with self.assertRaises(MultipleStatementsError):
            validate_query(self.WORKSPACE, "SELECT 1; SELECT 2")

    def test_validate_query_plans_without_executing(self):
        # EXPLAIN only plans the query: a statement that would sleep far beyond
        # the hardcoded validation timeout validates instantly instead of
        # raising QueryCanceled (it is never actually executed).
        validate_query(self.WORKSPACE, "SELECT pg_sleep(30)")
