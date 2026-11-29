from pathlib import Path
from datetime import datetime
import argparse
import json
import os
import sys

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT))

parser = argparse.ArgumentParser()

parser.add_argument(
    "--target",
    choices=["local", "production"],
    required=True,
)

parser.add_argument(
    "--output",
    required=True,
)

args = parser.parse_args()

os.environ["DJANGO_SETTINGS_MODULE"] = (
    "config.local_settings"
    if args.target == "local"
    else "config.settings"
)

if args.target == "production":
    os.environ["DJANGO_DEBUG"] = "False"

import django

django.setup()

from django.apps import apps
from django.conf import settings
from django.db import connection, transaction
from django.db.models import Count
from django.db.migrations.executor import MigrationExecutor
from django.core.checks import run_checks

config = connection.settings_dict

host = str(config.get("HOST", "")).lower()

database_name = str(config.get("NAME", ""))

local_hosts = {
    "localhost",
    "127.0.0.1",
    "::1",
}

if connection.vendor != "postgresql":
    raise SystemExit(
        "Unexpected database engine."
    )

if args.target == "local":
    if (
        host not in local_hosts
        or database_name != "pathimpact_local"
    ):
        raise SystemExit(
            "Local database isolation failed."
        )

else:
    if host in local_hosts:
        raise SystemExit(
            "Production audit resolved to a local database."
        )

    if not (
        host.endswith(".supabase.com")
        or host.endswith(".supabase.co")
    ):
        raise SystemExit(
            "Production host is not a recognized Supabase host. "
            "Review the configuration before continuing."
        )

    if database_name.startswith("test_"):
        raise SystemExit(
            "Production audit resolved to a test database."
        )

report = {
    "project": "PathImpact",
    "phase": "26B.1-26B.2",
    "generated_at": datetime.now().isoformat(),
    "target": args.target,
    "django_version": django.get_version(),
    "database_engine": connection.vendor,
    "database_target_verified": True,
    "read_only": True,
    "configuration": {},
    "django_checks": [],
    "migration_plan": [],
    "unknown_applied_migrations": [],
    "tables": [],
    "academic_programs": [],
    "security_review": [],
    "blockers": [],
    "limitations": [],
}

configuration = report["configuration"]

configuration.update({
    "debug": bool(settings.DEBUG),
    "allowed_hosts_configured": bool(settings.ALLOWED_HOSTS),
    "wildcard_allowed_host": "*" in settings.ALLOWED_HOSTS,
    "session_cookie_secure": bool(
        settings.SESSION_COOKIE_SECURE
    ),
    "session_cookie_httponly": bool(
        settings.SESSION_COOKIE_HTTPONLY
    ),
    "csrf_cookie_secure": bool(
        settings.CSRF_COOKIE_SECURE
    ),
    "ssl_redirect": bool(
        settings.SECURE_SSL_REDIRECT
    ),
    "hsts_seconds": settings.SECURE_HSTS_SECONDS,
    "csrf_trusted_origin_count": len(
        settings.CSRF_TRUSTED_ORIGINS
    ),
    "middleware_count": len(settings.MIDDLEWARE),
    "csrf_middleware_present": (
        "django.middleware.csrf.CsrfViewMiddleware"
        in settings.MIDDLEWARE
    ),
    "authentication_middleware_present": (
        "django.contrib.auth.middleware.AuthenticationMiddleware"
        in settings.MIDDLEWARE
    ),
    "security_middleware_present": (
        "django.middleware.security.SecurityMiddleware"
        in settings.MIDDLEWARE
    ),
    "session_middleware_present": (
        "django.contrib.sessions.middleware.SessionMiddleware"
        in settings.MIDDLEWARE
    ),
    "static_root_configured": bool(
        getattr(settings, "STATIC_ROOT", None)
    ),
    "database_sslmode": config.get(
        "OPTIONS", {}
    ).get(
        "sslmode",
        "Driver default",
    ),
})

if args.target == "production":
    requirements = {
        "DEBUG must be disabled": not settings.DEBUG,
        "Allowed hosts must be configured": bool(
            settings.ALLOWED_HOSTS
        ),
        "Wildcard allowed hosts require correction": (
            "*" not in settings.ALLOWED_HOSTS
        ),
        "Secure session cookies required": (
            settings.SESSION_COOKIE_SECURE
        ),
        "HttpOnly session cookies required": (
            settings.SESSION_COOKIE_HTTPONLY
        ),
        "Secure CSRF cookies required": (
            settings.CSRF_COOKIE_SECURE
        ),
        "CSRF middleware required": (
            configuration["csrf_middleware_present"]
        ),
        "Authentication middleware required": (
            configuration["authentication_middleware_present"]
        ),
        "Session middleware required": (
            configuration["session_middleware_present"]
        ),
        "Security middleware required": (
            configuration["security_middleware_present"]
        ),
    }

    for message, passed in requirements.items():
        if not passed:
            report["blockers"].append(message)

with transaction.atomic():
    with connection.cursor() as cursor:
        cursor.execute(
            "SET TRANSACTION ISOLATION LEVEL "
            "REPEATABLE READ READ ONLY"
        )

        cursor.execute(
            "SET LOCAL statement_timeout = '30s'"
        )

        cursor.execute(
            "SHOW transaction_read_only"
        )

        read_only = cursor.fetchone()[0]

        if read_only != "on":
            raise RuntimeError(
                "Read-only transaction could not be established."
            )

        cursor.execute("""
            SELECT
                COALESCE(
                    (
                        SELECT ssl
                        FROM pg_stat_ssl
                        WHERE pid = pg_backend_pid()
                    ),
                    FALSE
                )
        """)

        report["database_tls_active"] = bool(
            cursor.fetchone()[0]
        )

    if (
        args.target == "production"
        and not report["database_tls_active"]
    ):
        report["blockers"].append(
            "Production database TLS was not verified."
        )

    issues = run_checks(
        include_deployment_checks=(
            args.target == "production"
        )
    )

    for issue in issues:
        report["django_checks"].append({
            "id": issue.id,
            "level": issue.level,
            "message": issue.msg,
        })

        if issue.level >= 40:
            report["blockers"].append(
                "Django error: " + str(issue.id)
            )
        elif (
            args.target == "production"
            and issue.level >= 30
        ):
            report["security_review"].append(
                "Django warning: " + str(issue.id)
            )

    executor = MigrationExecutor(connection)

    executor.loader.check_consistent_history(
        connection
    )

    plan = executor.migration_plan(
        executor.loader.graph.leaf_nodes()
    )

    for migration, backwards in plan:
        report["migration_plan"].append({
            "application": migration.app_label,
            "migration": migration.name,
            "direction": (
                "backward" if backwards else "forward"
            ),
        })

        if backwards:
            report["blockers"].append(
                "Unexpected backward migration detected."
            )

    known = set(
        executor.loader.disk_migrations
    )

    for key in executor.loader.applied_migrations:
        if key[0] not in {
            "accounts", "assessments"
        }:
            continue

        if key not in known:
            report[
                "unknown_applied_migrations"
            ].append(
                ".".join(key)
            )

    if report["unknown_applied_migrations"]:
        report["blockers"].append(
            "Database contains applied application migrations "
            "absent from the current source."
        )

    if plan:
        report["security_review"].append(
            "Pending migrations require review before deployment."
        )

    app_models = [
        model
        for model in apps.get_models()
        if model._meta.app_label
        in {"accounts", "assessments"}
        and model._meta.managed
        and not model._meta.proxy
    ]

    with connection.cursor() as cursor:
        existing = set(
            connection.introspection.table_names(
                cursor
            )
        )

        cursor.execute("""
            SELECT rolname
            FROM pg_roles
            WHERE rolname IN (
                'anon',
                'authenticated'
            )
        """)

        api_roles = [
            row[0]
            for row in cursor.fetchall()
        ]

    for model in sorted(
        app_models,
        key=lambda item: item._meta.label_lower,
    ):
        name = model._meta.db_table

        entry = {
            "model": model._meta.label,
            "table": name,
            "exists": name in existing,
            "record_count": None,
            "rls_enabled": None,
            "rls_forced": None,
            "policy_count": None,
            "api_role_privileges": {},
        }

        if name not in existing:
            report["tables"].append(entry)

            report["security_review"].append(
                "Missing application table: " + name
            )

            continue

        quoted = connection.ops.quote_name(name)

        with connection.cursor() as cursor:
            cursor.execute(
                f"SELECT COUNT(*) FROM {quoted}"
            )

            entry["record_count"] = (
                cursor.fetchone()[0]
            )

            cursor.execute("""
                SELECT
                    c.relrowsecurity,
                    c.relforcerowsecurity,
                    n.nspname
                FROM pg_class c
                JOIN pg_namespace n
                  ON n.oid = c.relnamespace
                WHERE c.oid = to_regclass(%s)
            """, [name])

            row = cursor.fetchone()

            if row:
                entry["rls_enabled"] = bool(row[0])
                entry["rls_forced"] = bool(row[1])

                schema = row[2]

                cursor.execute("""
                    SELECT COUNT(*)
                    FROM pg_policies
                    WHERE schemaname = %s
                      AND tablename = %s
                """, [schema, name])

                entry["policy_count"] = (
                    cursor.fetchone()[0]
                )

            for role in api_roles:
                privileges = []

                for privilege in [
                    "SELECT",
                    "INSERT",
                    "UPDATE",
                    "DELETE",
                    "TRUNCATE",
                ]:
                    cursor.execute("""
                        SELECT has_table_privilege(
                            %s,
                            to_regclass(%s),
                            %s
                        )
                    """, [
                        role,
                        name,
                        privilege,
                    ])

                    if cursor.fetchone()[0]:
                        privileges.append(
                            privilege
                        )

                entry[
                    "api_role_privileges"
                ][role] = privileges

                if privileges:
                    if (
                        args.target == "production"
                        and not entry["rls_enabled"]
                    ):
                        report["blockers"].append(
                            f"{name}: {role} has table "
                            "privileges without RLS."
                        )
                    else:
                        report[
                            "security_review"
                        ].append(
                            f"{name}: review {role} grants "
                            "and applicable RLS policies."
                        )

        report["tables"].append(entry)

    from assessments.models import (
        AcademicProgram,
        Subject,
        SubjectCompetency,
        SubjectPrerequisite,
        CompetencyImpact,
    )

    academic_models = [
        AcademicProgram,
        Subject,
        SubjectCompetency,
        SubjectPrerequisite,
        CompetencyImpact,
    ]

    academic_tables_available = all(
        model._meta.db_table in existing
        for model in academic_models
    )

    if academic_tables_available:
        for program in (
            AcademicProgram.objects.order_by("code")
        ):
            subjects = Subject.objects.filter(
                program=program
            ).exclude(
                code="DB-FND"
            )

            assessable = subjects.annotate(
                mapped_count=Count(
                    "subjectcompetency",
                    distinct=True,
                )
            ).filter(
                mapped_count__gt=0
            ).count()

            mappings = SubjectCompetency.objects.filter(
                subject__in=subjects
            ).count()

            prerequisites = (
                SubjectPrerequisite.objects.filter(
                    prerequisite__in=subjects,
                    successor__in=subjects,
                ).count()
            )

            impacts = CompetencyImpact.objects.filter(
                prerequisite__prerequisite__in=subjects,
                prerequisite__successor__in=subjects,
            ).count()

            report["academic_programs"].append({
                "code": program.code,
                "name": program.name,
                "subjects": subjects.count(),
                "assessable": assessable,
                "mappings": mappings,
                "prerequisites": prerequisites,
                "impacts": impacts,
            })

    else:
        report["blockers"].append(
            "Required academic tables are missing."
        )

    transaction.set_rollback(True)

report["limitations"] = [
    "This is a read-only database and configuration snapshot.",
    "Production host configuration is not verified by this script.",
    "RLS policy correctness and API exposure settings require separate review.",
    "Views, functions, sequences and default grants require additional review.",
    "Equal record counts do not establish identical academic content.",
    "Source checkpoints are not production database backups.",
]

report["blockers"] = sorted(
    set(report["blockers"])
)

report["security_review"] = sorted(
    set(report["security_review"])
)

output = Path(args.output)

output.parent.mkdir(
    parents=True,
    exist_ok=True,
)

output.write_text(
    json.dumps(report, indent=2),
    encoding="utf-8",
)

print("=" * 65)
print("PATHIMPACT DATABASE AND CONFIGURATION AUDIT")
print("=" * 65)

print("Target:", args.target)
print("Django:", django.get_version())
print("Read-only transaction: VERIFIED")
print("Database TLS:", report["database_tls_active"])
print("DEBUG:", configuration["debug"])
print("Application models:", len(report["tables"]))
print("Pending migrations:", len(report["migration_plan"]))
print("Academic programs:", len(report["academic_programs"]))
print("Blockers:", len(report["blockers"]))
print("Review items:", len(report["security_review"]))

for blocker in report["blockers"]:
    print("[BLOCKER]", blocker)

for item in report["security_review"]:
    print("[REVIEW]", item)

print()
print("ACADEMIC COVERAGE")

for program in report["academic_programs"]:
    print(
        program["code"],
        "| Subjects:", program["subjects"],
        "| Assessable:", program["assessable"],
        "| Mappings:", program["mappings"],
        "| Prerequisites:", program["prerequisites"],
        "| Impacts:", program["impacts"],
    )

print()
print("Database writes: NONE")
print("Report:", output)

if report["blockers"]:
    print("STATUS: REVIEW REQUIRED")
else:
    print("STATUS: AUDIT COMPLETED")

connection.close()
