import ast
import json
import os
import subprocess
from pathlib import Path
from datetime import datetime

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "config.local_settings",
)

import django

django.setup()

from django.conf import settings
from django.db import connection
from django.urls import reverse, resolve
from django.template.loader import get_template
from django.contrib.staticfiles import finders
from django.db.migrations.executor import MigrationExecutor


ROOT = Path(settings.BASE_DIR)

results = []


def check(name, operation):
    try:
        detail = operation()

        results.append({
            "check": name,
            "passed": True,
            "detail": str(detail),
        })

        print("[PASS]", name)

    except Exception as exc:
        results.append({
            "check": name,
            "passed": False,
            "detail": type(exc).__name__,
        })

        print("[FAIL]", name, "-", type(exc).__name__)


def verify_database():
    config = connection.settings_dict

    assert str(config.get("HOST")) in {
        "localhost",
        "127.0.0.1",
        "::1",
    }

    assert str(config.get("NAME")) == "pathimpact_local"

    assert connection.vendor == "postgresql"

    return "Local PostgreSQL verified"


def verify_python():
    total = 0

    for directory in [
        "accounts",
        "assessments",
        "config",
    ]:
        for path in (ROOT / directory).rglob("*.py"):
            if "__pycache__" in path.parts:
                continue

            ast.parse(
                path.read_text(encoding="utf-8-sig"),
                filename=str(path),
            )

            total += 1

    return f"{total} Python files parsed"


def verify_migrations():
    executor = MigrationExecutor(connection)

    executor.loader.check_consistent_history(
        connection
    )

    plan = executor.migration_plan(
        executor.loader.graph.leaf_nodes()
    )

    assert not plan, "Unapplied migrations exist"

    return "Migration history is consistent"


def verify_route(name, kwargs=None):
    url = reverse(
        name,
        kwargs=kwargs,
    )

    match = resolve(url)

    assert match.view_name == name

    return url


def verify_template(name):
    get_template(name)

    return name


def verify_static(name):
    location = finders.find(name)

    assert location

    assert Path(location).is_file()

    assert Path(location).stat().st_size > 0

    return name


def verify_git():
    process = subprocess.run(
        ["git", "diff", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    assert process.returncode == 0

    return "Git diff validation passed"


def verify_secrets_ignored():
    for filename in [
        ".env",
        ".env.test",
    ]:
        process = subprocess.run(
            ["git", "check-ignore", filename],
            cwd=ROOT,
            capture_output=True,
        )

        assert process.returncode == 0, (
            f"{filename} is not ignored"
        )

        tracked = subprocess.run(
            [
                "git",
                "ls-files",
                "--error-unmatch",
                filename,
            ],
            cwd=ROOT,
            capture_output=True,
        )

        assert tracked.returncode != 0, (
            f"{filename} is tracked"
        )

    return "Environment files are ignored and untracked"


def verify_security_middleware():
    middleware = settings.MIDDLEWARE

    required = [
        "django.middleware.security.SecurityMiddleware",
        "django.contrib.sessions.middleware.SessionMiddleware",
        "django.middleware.csrf.CsrfViewMiddleware",
        "django.contrib.auth.middleware.AuthenticationMiddleware",
    ]

    for item in required:
        assert item in middleware, item

    return "Required middleware enabled"


def verify_cookie_security():
    assert settings.SESSION_COOKIE_HTTPONLY

    assert settings.SESSION_COOKIE_SAMESITE in {
        "Lax",
        "Strict",
    }

    assert settings.CSRF_COOKIE_SAMESITE in {
        "Lax",
        "Strict",
    }

    return "Session and CSRF cookie policies verified"


print("=" * 64)
print("PATHIMPACT FINAL SOURCE AND CONFIGURATION AUDIT")
print("=" * 64)

check("Local database isolation", verify_database)
check("Python syntax", verify_python)
check("Migration consistency", verify_migrations)
check("Git diff integrity", verify_git)
check("Environment file protection", verify_secrets_ignored)
check("Security middleware", verify_security_middleware)
check("Session cookie security", verify_cookie_security)

routes = [
    ("accounts:student_dashboard", None),
    ("accounts:profile", None),
    ("accounts:edit_profile", None),
    ("accounts:administrator_dashboard", None),
    ("accounts:academic_management", None),
    ("accounts:academic_management_export", None),
    ("accounts:notifications", None),
    ("accounts:notifications_read_all", None),
    ("accounts:notification_read", {"pk": 1}),
    ("accounts:onboarding_update", None),
    ("academic_pathway", None),
    ("assessment_create", None),
    ("assessment_index", None),
    ("assessment_detail", {"pk": 1}),
    ("path_impact_analyzer", None),
    ("readiness_results", None),
    ("academic_visualization", None),
    ("review_recommendations", None),
]

for name, kwargs in routes:
    check(
        "Route: " + name,
        lambda n=name, k=kwargs: verify_route(n, k),
    )

templates = [
    "accounts/base.html",
    "accounts/auth_base.html",
    "accounts/dashboard.html",
    "accounts/dashboard_overview.html",
    "accounts/academic_management.html",
    "accounts/notifications.html",
    "accounts/_student_experience.html",
    "assessments/academic_workspace.html",
    "assessments/analysis_workspace.html",
    "assessments/select_subject.html",
    "assessments/form.html",
    "assessments/curriculum_map.html",
    "assessments/consolidated_readiness.html",
    "assessments/review_plan.html",
]

for name in templates:
    check(
        "Template: " + name,
        lambda n=name: verify_template(n),
    )

assets = [
    "accounts/premium.css",
    "accounts/premium.js",
    "accounts/workspace_refinement.css",
    "accounts/dashboard_overview.css",
    "accounts/academic_management.css",
    "accounts/curriculum_structure.css",
    "accounts/curriculum_map.css",
    "accounts/curriculum_map.js",
    "accounts/consolidated_readiness.css",
    "accounts/review_plan.css",
    "accounts/review_plan.js",
    "accounts/subject_catalog.css",
    "accounts/subject_catalog.js",
    "accounts/persistent_experience.css",
    "accounts/persistent_experience.js",
    "accounts/responsive_accessibility.css",
    "accounts/responsive_accessibility.js",
]

for name in assets:
    check(
        "Static asset: " + name,
        lambda n=name: verify_static(n),
    )

passed = sum(
    item["passed"]
    for item in results
)

failed = len(results) - passed

report = {
    "project": "PathImpact",
    "phase": "25B",
    "created_at": datetime.now().isoformat(),
    "checks": len(results),
    "passed": passed,
    "failed": failed,
    "results": results,
}

destination = os.environ.get(
    "PATHIMPACT_QA_OUTPUT"
)

if destination:
    path = Path(destination)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

print()
print("=" * 64)
print("FINAL SOURCE AUDIT SUMMARY")
print("=" * 64)
print("Total checks:", len(results))
print("Passed:", passed)
print("Failed:", failed)

if failed:
    raise SystemExit(1)

print("SOURCE AUDIT PASSED")
