from .settings import *
from dotenv import dotenv_values
from django.core.exceptions import ImproperlyConfigured

TEST_ENV_FILE = BASE_DIR / ".env.test"

if not TEST_ENV_FILE.is_file():
    raise ImproperlyConfigured("Missing .env.test file.")

LOCAL_ENV = dotenv_values(
    TEST_ENV_FILE,
    interpolate=False,
)

LOCAL_PASSWORD = LOCAL_ENV.get("TEST_DB_PASSWORD")

if not LOCAL_PASSWORD or LOCAL_PASSWORD == "REPLACE_WITH_YOUR_LOCAL_TEST_PASSWORD":
    raise ImproperlyConfigured(
        "Valid TEST_DB_PASSWORD is required."
    )

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "pathimpact_local",
        "USER": "pathimpact_test",
        "PASSWORD": LOCAL_PASSWORD,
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

DEBUG = True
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

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.locmem.EmailBackend",
    },
}

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "pathimpact-local-development",
    },
}
