import argparse
import importlib.util
import json
import os
import sys

from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

parser = argparse.ArgumentParser()
parser.add_argument("--output", required=True)
args = parser.parse_args()

os.environ["DJANGO_SETTINGS_MODULE"] = "config.production_settings"
os.environ["DJANGO_DEBUG"] = "False"

import django

django.setup()

from django.conf import settings
from django.core.checks import run_checks

database = settings.DATABASES["default"]
options = database.get("OPTIONS", {})
hosts = list(settings.ALLOWED_HOSTS)
origins = list(settings.CSRF_TRUSTED_ORIGINS)

middleware = list(settings.MIDDLEWARE)

checks = {
    "debug_disabled": not settings.DEBUG,

    "secret_key_configured": bool(settings.SECRET_KEY),

    "allowed_hosts_configured": bool(hosts) and "*" not in hosts,

    "csrf_origins_configured": bool(origins),

    "secure_session_cookie": bool(
        settings.SESSION_COOKIE_SECURE
    ),

    "secure_csrf_cookie": bool(
        settings.CSRF_COOKIE_SECURE
    ),

    "session_cookie_httponly": bool(
        settings.SESSION_COOKIE_HTTPONLY
    ),

    "https_redirect_enabled": bool(
        settings.SECURE_SSL_REDIRECT
    ),

    "hsts_enabled": settings.SECURE_HSTS_SECONDS > 0,

    "security_middleware": (
        "django.middleware.security.SecurityMiddleware"
        in middleware
    ),

    "csrf_middleware": (
        "django.middleware.csrf.CsrfViewMiddleware"
        in middleware
    ),

    "authentication_middleware": (
        "django.contrib.auth.middleware.AuthenticationMiddleware"
        in middleware
    ),

    "clickjacking_middleware": (
        "django.middleware.clickjacking.XFrameOptionsMiddleware"
        in middleware
    ),

    "postgresql_configured": (
        "postgresql" in database.get("ENGINE", "")
    ),

    "database_transport_encrypted": (
        options.get("sslmode") in {
            "require",
            "verify-ca",
            "verify-full",
        }
    ),

    "database_hostname_verified": (
        options.get("sslmode") == "verify-full"
    ),

    "smtp_backend_configured": (
        settings.EMAIL_BACKEND ==
        "django.core.mail.backends.smtp.EmailBackend"
    ),

    "smtp_host_configured": bool(
        settings.EMAIL_HOST
    ),

    "smtp_username_configured": bool(
        settings.EMAIL_HOST_USER
    ),

    "smtp_password_configured": bool(
        settings.EMAIL_HOST_PASSWORD
    ),

    "smtp_encryption_configured": bool(
        settings.EMAIL_USE_TLS or settings.EMAIL_USE_SSL
    ),

    "static_root_configured": bool(
        settings.STATIC_ROOT
    ),

    "static_url_configured": bool(
        settings.STATIC_URL
    ),

    "wsgi_application_configured": bool(
        settings.WSGI_APPLICATION
    ),
}

dependencies = {
    "gunicorn": (
        importlib.util.find_spec("gunicorn") is not None
    ),

    "whitenoise": (
        importlib.util.find_spec("whitenoise") is not None
    ),

    "psycopg": (
        importlib.util.find_spec("psycopg") is not None
    ),

    "psycopg2": (
        importlib.util.find_spec("psycopg2") is not None
    ),
}

deployment_checks = run_checks(
    include_deployment_checks=True
)

report = {
    "phase": "26B.5",

    "generated_at": datetime.now().isoformat(),

    "django_version": django.get_version(),

    "python_version": sys.version.split()[0],

    "settings_module": settings.SETTINGS_MODULE,

    "checks": checks,

    "dependencies": dependencies,

    "allowed_host_count": len(hosts),

    "csrf_origin_count": len(origins),

    "database_sslmode": options.get(
        "sslmode", "not configured"
    ),

    "smtp_port": settings.EMAIL_PORT,

    "email_backend": settings.EMAIL_BACKEND,

    "django_deployment_checks": [
        {
            "id": item.id,
            "level": item.level,
        }
        for item in deployment_checks
    ],

    "passed_count": sum(checks.values()),

    "review_count": sum(
        not value for value in checks.values()
    ),

    "review_required": [
        name
        for name, value in checks.items()
        if not value
    ],

    "live_https_verified": False,

    "smtp_delivery_verified": False,

    "database_connection_tested": False,
}

output = Path(args.output)

output.parent.mkdir(
    parents=True,
    exist_ok=True
)

output.write_text(
    json.dumps(report, indent=2),
    encoding="utf-8"
)

print("=" * 65)
print("PATHIMPACT FINAL HOSTING READINESS")
print("=" * 65)

for name, value in checks.items():
    status = "PASS" if value else "REVIEW"
    print(f"[{status}] {name}")

print("\nHOSTING DEPENDENCIES")

for name, value in dependencies.items():
    status = "AVAILABLE" if value else "NOT INSTALLED"
    print(f"[{status}] {name}")

print("\nDJANGO DEPLOYMENT CHECKS")

for item in deployment_checks:
    print(f"{item.id}: level={item.level}")

print("=" * 65)
print("Passed:", report["passed_count"])
print("Requires review:", report["review_count"])
print("Evidence:", output)
print("=" * 65)
