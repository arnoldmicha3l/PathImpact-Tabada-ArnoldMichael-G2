import os
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured

from .settings import *

DEBUG = False

SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

CSRF_COOKIE_SECURE = True
CSRF_COOKIE_SAMESITE = "Lax"

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

SECURE_SSL_REDIRECT = True

SECURE_HSTS_SECONDS = int(
    os.environ.get(
        "PATHIMPACT_HSTS_SECONDS",
        "0",
    )
)

SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False

if os.environ.get(
    "PATHIMPACT_TRUST_HTTPS_PROXY",
    "False",
).lower() == "true":
    SECURE_PROXY_SSL_HEADER = (
        "HTTP_X_FORWARDED_PROTO",
        "https",
    )

production_hosts = os.environ.get(
    "PATHIMPACT_PRODUCTION_HOSTS",
    "",
)

if not production_hosts.strip():
    raise ImproperlyConfigured(
        "PATHIMPACT_PRODUCTION_HOSTS must be configured."
    )

ALLOWED_HOSTS = [
    value.strip()
    for value in production_hosts.split(",")
    if value.strip()
]

if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        "Explicit production hosts required."
    )

CSRF_TRUSTED_ORIGINS = [
    "https://" + host
    for host in ALLOWED_HOSTS
]

STATIC_ROOT = BASE_DIR / "staticfiles"

DATABASES = deepcopy(DATABASES)

DATABASES["default"].setdefault(
    "OPTIONS",
    {},
)

DATABASES["default"]["OPTIONS"]["sslmode"] = (
    os.environ.get(
        "PATHIMPACT_DATABASE_SSLMODE",
        "require",
    )
)

if DATABASES["default"]["OPTIONS"]["sslmode"] not in {
    "require",
    "verify-ca",
    "verify-full",
}:
    raise ImproperlyConfigured(
        "Production database encryption required."
    )

# ============================================================
# PD4 | OPTIONAL PRODUCTION EMAIL
# ============================================================

email_mode = os.environ.get(
    "PATHIMPACT_EMAIL_MODE",
    "disabled",
).strip().lower()

if email_mode == "disabled":
    # Outbound email is not implemented in the academic demo.
    # Do not send messages or expose their contents in logs.
    MAILERS = {
        "default": {
            "BACKEND": "django.core.mail.backends.dummy.EmailBackend",
        }
    }

elif email_mode == "smtp":
    smtp_host = os.environ.get(
        "PATHIMPACT_SMTP_HOST",
        "",
    )

    smtp_user = os.environ.get(
        "PATHIMPACT_SMTP_USER",
        "",
    )

    smtp_password = os.environ.get(
        "PATHIMPACT_SMTP_PASSWORD",
        "",
    )

    smtp_sender = os.environ.get(
        "PATHIMPACT_SMTP_FROM",
        "",
    )

    if not all([
        smtp_host,
        smtp_user,
        smtp_password,
        smtp_sender,
    ]):
        raise ImproperlyConfigured(
            "Production SMTP configuration is incomplete."
        )

    EMAIL_BACKEND = (
        "django.core.mail.backends.smtp.EmailBackend"
    )

    EMAIL_HOST = smtp_host

    EMAIL_PORT = int(
        os.environ.get(
            "PATHIMPACT_SMTP_PORT",
            "587",
        )
    )

    EMAIL_HOST_USER = smtp_user

    EMAIL_HOST_PASSWORD = smtp_password

    EMAIL_USE_TLS = EMAIL_PORT != 465

    EMAIL_USE_SSL = EMAIL_PORT == 465

    EMAIL_TIMEOUT = 20

    DEFAULT_FROM_EMAIL = smtp_sender

    SERVER_EMAIL = smtp_sender

    MAILERS = {
        "default": {
            "BACKEND": EMAIL_BACKEND,
            "HOST": EMAIL_HOST,
            "PORT": EMAIL_PORT,
            "USERNAME": EMAIL_HOST_USER,
            "PASSWORD": EMAIL_HOST_PASSWORD,
            "USE_TLS": EMAIL_USE_TLS,
            "USE_SSL": EMAIL_USE_SSL,
            "TIMEOUT": EMAIL_TIMEOUT,
        }
    }

else:
    raise ImproperlyConfigured(
        "PATHIMPACT_EMAIL_MODE must be disabled or smtp."
    )


# ============================================================
# PD4 | PRODUCTION STATIC FILES
# ============================================================

STATIC_URL = "/static/"

MIDDLEWARE = list(MIDDLEWARE)

whitenoise_middleware = "whitenoise.middleware.WhiteNoiseMiddleware"

if whitenoise_middleware not in MIDDLEWARE:
    security_index = MIDDLEWARE.index(
        "django.middleware.security.SecurityMiddleware"
    )

    MIDDLEWARE.insert(
        security_index + 1,
        whitenoise_middleware,
    )

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": (
            "whitenoise.storage.CompressedManifestStaticFilesStorage"
        ),
    },
}


# ============================================================
# PD4 | DJANGO MAILERS COMPATIBILITY
# ============================================================

# MAILERS already contains the production email configuration.
# Remove deprecated settings from the exported namespace.

if "MAILERS" in globals():
    for _legacy_email_setting in (
        "EMAIL_BACKEND",
        "EMAIL_HOST",
        "EMAIL_HOST_PASSWORD",
        "EMAIL_HOST_USER",
        "EMAIL_PORT",
        "EMAIL_TIMEOUT",
        "EMAIL_USE_SSL",
        "EMAIL_USE_TLS",
        "EMAIL_SSL_CERTFILE",
        "EMAIL_SSL_KEYFILE",
    ):
        globals().pop(_legacy_email_setting, None)


# PD4 | INTENTIONAL EMAIL DISABLEMENT
# The academic demonstration does not implement outbound email.
# Acknowledge mail.E001 only when email is explicitly disabled.
# All other deployment checks remain enabled.

if email_mode == "disabled":
    SILENCED_SYSTEM_CHECKS = list(
        globals().get("SILENCED_SYSTEM_CHECKS", [])
    )

    if "mail.E001" not in SILENCED_SYSTEM_CHECKS:
        SILENCED_SYSTEM_CHECKS.append("mail.E001")


# PD4 | PRODUCTION EXCEPTION LOGGING

LOGGING = deepcopy(globals().get("LOGGING", {}))
LOGGING.setdefault("version", 1)
LOGGING.setdefault("disable_existing_loggers", False)

LOGGING.setdefault("formatters", {})["pd4_error"] = {
    "format": "{asctime} {levelname} {name}: {message}",
    "style": "{",
}

LOGGING.setdefault("handlers", {})["pd4_console"] = {
    "class": "logging.StreamHandler",
    "level": "ERROR",
    "formatter": "pd4_error",
    "stream": "ext://sys.stderr",
}

LOGGING.setdefault("loggers", {})["django.request"] = {
    "handlers": ["pd4_console"],
    "level": "ERROR",
    "propagate": False,
}
