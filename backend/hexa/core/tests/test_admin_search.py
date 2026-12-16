from django.contrib import admin
from django.core.exceptions import FieldDoesNotExist
from django.db import connection
from django.test import SimpleTestCase
from django.urls import reverse

from hexa.core.lookups import CASE_INSENSITIVE_COLLATION, PatternCollationMixin
from hexa.core.test import TestCase
from hexa.data_studio.models import QueryLog
from hexa.user_management.models import User
from hexa.workspaces.tests.testutils import create_workspace


def resolve_search_field(model, search_field):
    """The model field a ``search_fields`` entry matches with LIKE, or None.

    None for exact (``=``) searches, explicit lookups and annotations, which the
    admin does not turn into LIKE on a model column.
    """
    if search_field.startswith("="):
        return None
    path = search_field.lstrip("^@").split("__")
    field = None
    for part in path:
        try:
            field = model._meta.get_field(part)
        except FieldDoesNotExist:
            return None
        if field.is_relation:
            model = field.related_model
    return None if field.is_relation else field


class AdminSearchCollationTest(SimpleTestCase):
    """Admin searches on ``case_insensitive`` columns must use the collation-aware lookups."""

    maxDiff = None

    def test_admin_searches_on_case_insensitive_columns_use_pattern_lookups(self):
        unsupported = [
            f"{model.__name__}.{search_field}"
            for model, model_admin in admin.site._registry.items()
            for search_field in model_admin.search_fields or ()
            if (field := resolve_search_field(model, search_field)) is not None
            and getattr(field, "db_collation", None) == CASE_INSENSITIVE_COLLATION
            and not issubclass(field.get_lookup("icontains"), PatternCollationMixin)
        ]

        self.assertEqual([], unsupported)


def use_nondeterministic_email_collation():
    """Give the ``case_insensitive`` columns the nondeterministic collation production has."""
    with connection.cursor() as cursor:
        cursor.execute(
            "CREATE COLLATION case_insensitive_nondeterministic "
            "(provider = icu, locale = 'und-u-ks-level2', deterministic = false)"
        )
        cursor.execute(
            "SELECT table_name, column_name, character_maximum_length "
            "FROM information_schema.columns "
            "WHERE collation_name = 'case_insensitive' AND table_schema = 'public'"
        )
        for table, column, max_length in cursor.fetchall():
            # LIKE indexes can't use a nondeterministic collation, so production has none.
            cursor.execute(
                "SELECT indexname FROM pg_indexes WHERE tablename = %s "
                "AND indexdef LIKE %s",
                [table, f"%({column} varchar_pattern_ops)%"],
            )
            for (index,) in cursor.fetchall():
                cursor.execute(f'DROP INDEX "{index}"')
            cursor.execute(
                f'ALTER TABLE "{table}" ALTER COLUMN "{column}" '
                f"TYPE varchar({max_length}) COLLATE case_insensitive_nondeterministic"
            )


class PatternLookupsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        use_nondeterministic_email_collation()
        cls.JANE = User.objects.create_user("jane@openhexa.org", "password")

    def test_pattern_lookups(self):
        for lookup, value in [
            ("contains", "ane@open"),
            ("icontains", "ANE@OPEN"),
            ("startswith", "jane"),
            ("istartswith", "JANE"),
            ("endswith", "openhexa.org"),
            ("iendswith", "OPENHEXA.ORG"),
        ]:
            with self.subTest(lookup=lookup):
                self.assertEqual(
                    [self.JANE],
                    list(User.objects.filter(**{f"email__{lookup}": value})),
                )


class QueryLogAdminSearchTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        use_nondeterministic_email_collation()
        cls.STAFF = User.objects.create_user(
            "staff@openhexa.org", "password", is_staff=True, is_superuser=True
        )
        cls.JANE = User.objects.create_user("jane@openhexa.org", "password")
        workspace = create_workspace(cls.STAFF, name="Senegal", description="")
        QueryLog.objects.create(
            workspace=workspace,
            user=cls.JANE,
            query="SELECT 1",
            status=QueryLog.Status.SUCCESS,
            target="workspace",
        )

    def setUp(self):
        self.client.force_login(self.STAFF)

    def test_search_by_email(self):
        response = self.client.get(
            reverse("admin:data_studio_querylog_changelist"), {"q": "JANE@openhexa"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["cl"].result_count, 1)
