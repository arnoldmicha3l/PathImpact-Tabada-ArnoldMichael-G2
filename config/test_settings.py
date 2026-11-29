"""
PathImpact isolated PostgreSQL testing configuration.

Usage:
    python manage.py test --settings=config.test_settings --keepdb

This configuration uses local PostgreSQL exclusively.
Normal application settings and remote database records
remain unchanged.
"""

import sys

from dotenv import dotenv_values
from django.core.exceptions import ImproperlyConfigured

from .settings import *


# ============================================================
# 01 | TESTING ENVIRONMENT PROTECTION
# ============================================================

if len(sys.argv) < 2 or sys.argv[1] not in {
    "test",
    "check",
    "shell",
}:
    raise ImproperlyConfigured(
        "Local test settings are restricted to "
        "test, check, and shell commands."
    )


# ============================================================
# 02 | PRIVATE LOCAL TEST CREDENTIALS
# ============================================================

TEST_ENV_FILE = BASE_DIR / ".env.test"

if not TEST_ENV_FILE.is_file():
    raise ImproperlyConfigured(
        "Missing .env.test. Create the private local "
        "testing configuration before running tests."
    )

TEST_ENV = dotenv_values(
    TEST_ENV_FILE,
    interpolate=False,
)

TEST_DB_PASSWORD = TEST_ENV.get("TEST_DB_PASSWORD")

if (
    not TEST_DB_PASSWORD
    or TEST_DB_PASSWORD
    == "REPLACE_WITH_YOUR_LOCAL_TEST_PASSWORD"
):
    raise ImproperlyConfigured(
        "A valid local PostgreSQL testing password "
        "is required."
    )


# ============================================================
# 03 | ISOLATED LOCAL POSTGRESQL DATABASE
# ============================================================

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "pathimpact_local",
        "USER": "pathimpact_test",
        "PASSWORD": TEST_DB_PASSWORD,
        "HOST": "127.0.0.1",
        "PORT": "5432",
        "CONN_MAX_AGE": 0,
        "OPTIONS": {
            "sslmode": "disable",
            "connect_timeout": 5,
        },
        "TEST": {
            "NAME": "test_pathimpact_local",
        },
    }
}


# ============================================================
# 04 | LOCAL TESTING SECURITY SETTINGS
# ============================================================

DEBUG = False

PRODUCTION_MODE = False

ALLOWED_HOSTS = [
    "localhost",
    "127.0.0.1",
    "testserver",
]

SECURE_SSL_REDIRECT = False

SESSION_COOKIE_SECURE = False

CSRF_COOKIE_SECURE = False

SECURE_HSTS_SECONDS = 0

SECURE_HSTS_INCLUDE_SUBDOMAINS = False

SECURE_HSTS_PRELOAD = False


# ============================================================
# 05 | DJANGO 6.1 EMAIL CONFIGURATION
# ============================================================

# Use MAILERS instead of the deprecated EMAIL_BACKEND.
# All test emails remain in memory.

MAILERS = {
    "default": {
        "BACKEND": (
            "django.core.mail.backends.locmem.EmailBackend"
        ),
    },
}


# ============================================================
# 06 | ISOLATED LOCAL CACHE
# ============================================================

CACHES = {
    "default": {
        "BACKEND": (
            "django.core.cache.backends.locmem.LocMemCache"
        ),
        "LOCATION": "pathimpact-local-test-cache",
    }
}


# ============================================================
# 07 | DATABASE ISOLATION SAFETY CHECK
# ============================================================

database = DATABASES["default"]

if (
    database["ENGINE"]
    != "django.db.backends.postgresql"
    or database["HOST"] != "127.0.0.1"
    or database["PORT"] != "5432"
    or database["NAME"] != "pathimpact_local"
    or database["USER"] != "pathimpact_test"
    or database["TEST"]["NAME"]
    != "test_pathimpact_local"
):
    raise ImproperlyConfigured(
        "Unsafe testing database configuration detected."
    )