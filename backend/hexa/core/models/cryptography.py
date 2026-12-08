import typing

from cryptography.fernet import Fernet, MultiFernet
from django.conf import settings
from django.db import models


def get_fernet() -> MultiFernet:
    """Return the cipher for encrypted fields.

    Encrypts with ENCRYPTION_KEY and decrypts with ENCRYPTION_KEY or any of
    ENCRYPTION_KEY_FALLBACKS, so existing values stay readable while a key is
    being rotated (see the reencrypt_secrets command).
    """
    keys = [settings.ENCRYPTION_KEY, *settings.ENCRYPTION_KEY_FALLBACKS]

    return MultiFernet([Fernet(key) for key in keys])


class EncryptedTextField(models.TextField):
    description = "A Fernet-encrypted text field"

    def from_db_value(
        self,
        value: typing.Optional[str],
        expression: typing.Optional[str],
        connection: typing.Any,
    ) -> typing.Optional[str]:
        if value is None:
            return value

        return get_fernet().decrypt(value.encode("utf-8")).decode("utf-8")

    def get_db_prep_value(
        self,
        value: typing.Optional[str],
        connection: typing.Any,
        prepared: bool = False,
    ) -> typing.Optional[str]:
        db_prep_value = super().get_db_prep_value(value, connection, prepared)
        if db_prep_value is None:
            return

        return get_fernet().encrypt(value.encode("utf-8")).decode("utf-8")
