import os

# Logfire (configured in hexa.assistant.apps) must not export spans during
# tests: its gzipped OTLP requests get captured by `responses` mocks and break
# tests that inspect mocked request bodies.
os.environ["LOGFIRE_SEND_TO_LOGFIRE"] = "false"

STORAGE_BACKEND = "dummy"

from .base import *  # noqa: E402, F401, F403

DEBUG = False

# Speed up tests: the default PBKDF2 hasher is intentionally slow (~100ms per
# hash), which adds up since many tests create users in setUp/setUpTestData.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# An allowlist set in a developer's environment would otherwise refuse most test emails.
SIGNUP_ALLOWED_EMAIL_DOMAINS = set()

ALLOWED_HOSTS = ["*"]
CORS_ALLOWED_ORIGINS = ["http://localhost:3000"]
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = ["http://localhost:3000"]

# Custom test runner
TEST_RUNNER = "hexa.core.test.runner.DiscoverRunner"
WORKSPACE_STORAGE_BACKEND = {"engine": "hexa.files.backends.dummy.DummyStorageClient"}

if "hexa.plugins.connector_accessmod" in INSTALLED_APPS:  # noqa: F405
    # Accessmod settings
    ACCESSMOD_BUCKET_NAME = "s3://hexa-demo-accessmod"
    ACCESSMOD_MANAGE_REQUESTS_URL = "http://localhost:3000/admin/access-requests"
    ACCESSMOD_SET_PASSWORD_URL = "http://localhost:3000/account/set-password"

ASSISTANT_MANAGED_AGENT_MODELS = ""
ASSISTANT_MODEL_PRICES = ""

NEW_FRONTEND_DOMAIN = "http://localhost:3000"
NOTEBOOKS_URL = "http://localhost:8001"

GIT_SERVER_URL = "http://forgejo-test:3000"
GIT_SERVER_ADMIN_USERNAME = "testuser"
GIT_SERVER_ADMIN_PASSWORD = "testpass"
GIT_PROXY_USERNAME = "openhexa-proxy"
GIT_PROXY_PASSWORD = "openhexa-proxy"

AZURITE_TEST_SERVER = os.getenv(
    "AZURITE_TEST_SERVER", "http://host.docker.internal:10000/"
)

# Django's test client logs in without a request, which django-axes refuses. Tests of
# the login lockout turn it back on.
AXES_ENABLED = False

# Many tests log in as a superuser without a 2FA device. Tests of the enforcement turn
# it back on.
SUPERUSER_TWO_FACTOR_REQUIRED = False
