"""
PathImpact Phase 19
Read-only application acceptance audit.

This script does not create, modify, or delete
academic records or student assessments.
"""

import os
import sys
from datetime import datetime
from pathlib import Path

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "config.settings",
)

import django

django.setup()

from django.conf import settings
from django.core.checks import run_checks, ERROR
from django.contrib.staticfiles import finders
from django.urls import (
    get_resolver,
    URLPattern,
    URLResolver,
)


ROOT = Path(__file__).resolve().parent

results = []


def record(category, name, passed, detail=""):
    status = "PASS" if passed else "FAIL"

    results.append({
        "category": category,
        "name": name,
        "status": status,
        "detail": detail,
    })

    print(
        f"[{status}] {category} | "
        f"{name} | {detail}"
    )


def heading(title):
    print()
    print("=" * 65)
    print(title)
    print("=" * 65)


def walk_urls(patterns, prefix="", namespace=""):
    for pattern in patterns:

        route = prefix + str(pattern.pattern)

        if isinstance(pattern, URLPattern):

            name = pattern.name or ""

            if namespace and name:
                name = f"{namespace}:{name}"

            yield route, name

        elif isinstance(pattern, URLResolver):

            child_namespace = namespace

            if pattern.namespace:
                child_namespace = (
                    f"{namespace}:{pattern.namespace}"
                    if namespace
                    else pattern.namespace
                )

            yield from walk_urls(
                pattern.url_patterns,
                route,
                child_namespace,
            )


def check_configuration():

    heading("01 | APPLICATION CONFIGURATION")

    issues = run_checks()

    errors = [
        issue
        for issue in issues
        if issue.level >= ERROR
    ]

    record(
        "Configuration",
        "Django system checks",
        not errors,
        f"{len(errors)} errors",
    )

    record(
        "Configuration",
        "Local development mode",
        settings.DEBUG is True,
        f"DEBUG={settings.DEBUG}",
    )

    record(
        "Configuration",
        "Static URL",
        bool(settings.STATIC_URL),
        str(settings.STATIC_URL),
    )

    record(
        "Configuration",
        "CSRF middleware",
        (
            "django.middleware.csrf.CsrfViewMiddleware"
            in settings.MIDDLEWARE
        ),
    )

    record(
        "Configuration",
        "Authentication middleware",
        (
            "django.contrib.auth.middleware."
            "AuthenticationMiddleware"
            in settings.MIDDLEWARE
        ),
    )

    record(
        "Configuration",
        "Session middleware",
        (
            "django.contrib.sessions.middleware."
            "SessionMiddleware"
            in settings.MIDDLEWARE
        ),
    )


def check_static_assets():

    heading("02 | STATIC ASSETS")

    assets = [
        "accounts/pathimpact.css",
        "accounts/workspace.css",
        "accounts/premium.css",
        "accounts/premium.js",
        "accounts/auth.css",
        "accounts/academic_workspace.css",
        "accounts/academic_pathway.css",
        "accounts/assessments.css",
        "accounts/results.css",
        "accounts/analysis_workspace.css",
    ]

    for asset in assets:

        location = finders.find(asset)

        record(
            "Static assets",
            asset,
            bool(location),
            str(location or "Asset not found"),
        )


def check_templates():

    heading("03 | REQUIRED TEMPLATES")

    templates = [
        "accounts/templates/accounts/base.html",
        "accounts/templates/accounts/auth_base.html",
        (
            "assessments/templates/assessments/"
            "academic_workspace.html"
        ),
        (
            "assessments/templates/assessments/"
            "analysis_workspace.html"
        ),
        (
            "assessments/templates/assessments/"
            "select_subject.html"
        ),
        (
            "assessments/templates/assessments/"
            "form.html"
        ),
        (
            "assessments/templates/assessments/"
            "index.html"
        ),
    ]

    for relative in templates:

        path = ROOT / relative

        record(
            "Templates",
            relative,
            path.is_file(),
        )

    form = (
        ROOT
        / "assessments"
        / "templates"
        / "assessments"
        / "form.html"
    )

    if form.is_file():

        content = form.read_text(
            encoding="utf-8-sig"
        )

        record(
            "Assessment",
            "Explicit subject submission",
            'name="subject"' in content,
        )

        record(
            "Assessment",
            "CSRF token",
            "{% csrf_token %}" in content,
        )


def check_routes():

    heading("04 | APPLICATION ROUTES")

    routes = list(
        walk_urls(
            get_resolver().url_patterns
        )
    )

    route_names = {
        name
        for route, name in routes
        if name
    }

    required = [
        "assessment_create",
        "assessment_delete",
    ]

    for name in required:

        record(
            "Routes",
            name,
            name in route_names,
        )

    print()
    print("DISCOVERED URL PATTERNS")
    print("-" * 65)

    for route, name in routes:
        print(
            f"/{route} | "
            f"{name or '(unnamed)'}"
        )

    return routes


def save_report(routes):

    heading("05 | ACCEPTANCE AUDIT SUMMARY")

    passed = sum(
        item["status"] == "PASS"
        for item in results
    )

    failed = sum(
        item["status"] == "FAIL"
        for item in results
    )

    total = len(results)

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    destination = Path(
        os.environ.get(
            "PATHIMPACT_REPORT_DIR",
            str(ROOT),
        )
    )

    destination.mkdir(
        parents=True,
        exist_ok=True,
    )

    report = destination / (
        f"PathImpact_Phase19_Acceptance_"
        f"{timestamp}.txt"
    )

    lines = [
        "PATHIMPACT PHASE 19 ACCEPTANCE AUDIT",
        f"Generated: {datetime.now().isoformat()}",
        f"Django: {django.get_version()}",
        f"Total checks: {total}",
        f"Passed: {passed}",
        f"Failed: {failed}",
        "",
        "CHECK RESULTS",
        "-" * 65,
    ]

    for item in results:

        lines.append(
            f"[{item['status']}] "
            f"{item['category']} | "
            f"{item['name']} | "
            f"{item['detail']}"
        )

    lines.extend([
        "",
        "DISCOVERED ROUTES",
        "-" * 65,
    ])

    for route, name in routes:
        lines.append(f"/{route} | {name}")

    lines.extend([
        "",
        "IMPORTANT LIMITATIONS",
        "This is a structural acceptance audit.",
        "Visual browser acceptance remains manual.",
        "No academic records were modified.",
    ])

    report.write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )

    print(f"Total checks: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Evidence: {report}")

    if failed:
        print("ACCEPTANCE AUDIT REQUIRES REVIEW")
        return 1

    print("STRUCTURAL ACCEPTANCE AUDIT PASSED")

    return 0


def main():

    check_configuration()
    check_static_assets()
    check_templates()

    routes = check_routes()

    return save_report(routes)


if __name__ == "__main__":
    sys.exit(main())
