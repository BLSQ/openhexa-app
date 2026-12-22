from io import StringIO

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection, models
from django.db.models.functions import Cast
from django.test import override_settings

from hexa.core.models.cryptography import EncryptedTextField
from hexa.core.test import TestCase
from hexa.superset.models import SupersetInstance
from hexa.user_management.models import Organization


class ModelsTest(TestCase):
    def test_encrypted_field_get_db_prep_value(self):
        field = EncryptedTextField()
        self.assertNotEqual(
            "john123", field.get_db_prep_value("john123", connection=connection)
        )

    def test_encrypted_field_get_db_prep_value_none(self):
        field = EncryptedTextField()
        self.assertEqual(None, field.get_db_prep_value(None, connection=connection))

    def test_encrypted_field_from_db_value(self):
        field = EncryptedTextField()
        self.assertEqual(
            "john123",
            field.from_db_value(
                Fernet(settings.ENCRYPTION_KEY).encrypt(b"john123").decode("utf-8"),
                expression=None,
                connection=connection,
            ),
        )

    def test_encrypted_field_from_db_value_none(self):
        field = EncryptedTextField()
        self.assertEqual(
            None, field.from_db_value(None, expression=None, connection=connection)
        )

    def test_encrypted_field_from_db_value_fallback_key(self):
        old_key = Fernet.generate_key().decode("utf-8")
        token = Fernet(old_key).encrypt(b"john123").decode("utf-8")
        field = EncryptedTextField()

        with self.assertRaises(InvalidToken):
            field.from_db_value(token, expression=None, connection=connection)
        with override_settings(ENCRYPTION_KEY_FALLBACKS=[old_key]):
            self.assertEqual(
                "john123",
                field.from_db_value(token, expression=None, connection=connection),
            )


class ReencryptSecretsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.OLD_KEY = Fernet.generate_key().decode("utf-8")
        cls.NEW_KEY = Fernet.generate_key().decode("utf-8")
        with override_settings(ENCRYPTION_KEY=cls.OLD_KEY):
            cls.INSTANCE = SupersetInstance.objects.create(
                name="Superset",
                organization=Organization.objects.create(name="Bluesquare"),
                url="https://superset.invalid",
                api_username="api",
                api_password="s3cret",
            )

    def raw_password(self):
        return (
            SupersetInstance.objects.filter(pk=self.INSTANCE.pk)
            .annotate(raw=Cast("api_password", models.TextField()))
            .values_list("raw", flat=True)
            .get()
        )

    def test_reencrypt_secrets(self):
        with override_settings(
            ENCRYPTION_KEY=self.NEW_KEY, ENCRYPTION_KEY_FALLBACKS=[self.OLD_KEY]
        ):
            call_command("reencrypt_secrets", stdout=StringIO())

        self.assertEqual(
            b"s3cret", Fernet(self.NEW_KEY).decrypt(self.raw_password().encode())
        )
        with self.assertRaises(InvalidToken):
            Fernet(self.OLD_KEY).decrypt(self.raw_password().encode())

    def test_reencrypt_secrets_dry_run(self):
        before = self.raw_password()
        out = StringIO()
        with override_settings(
            ENCRYPTION_KEY=self.NEW_KEY, ENCRYPTION_KEY_FALLBACKS=[self.OLD_KEY]
        ):
            call_command("reencrypt_secrets", "--dry-run", stdout=out)

        self.assertEqual(before, self.raw_password())
        self.assertIn("superset.SupersetInstance: 1 to rotate", out.getvalue())

    def test_reencrypt_secrets_already_current(self):
        before = self.raw_password()
        with override_settings(ENCRYPTION_KEY=self.OLD_KEY):
            call_command("reencrypt_secrets", stdout=StringIO())

        self.assertEqual(before, self.raw_password())

    def test_reencrypt_secrets_unknown_key(self):
        with override_settings(ENCRYPTION_KEY=self.NEW_KEY):
            with self.assertRaises(CommandError):
                call_command("reencrypt_secrets", stdout=StringIO(), stderr=StringIO())
