import argparse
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

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
os.environ["DJANGO_DEBUG"] = "False"

import django

django.setup()

from django.db import connection, transaction
from django.db.migrations.executor import MigrationExecutor

host = str(
    connection.settings_dict.get("HOST", "")
).lower()

if not host.endswith((".supabase.com", ".supabase.co")):
    raise SystemExit("Unexpected production host.")

report = {
    "phase": "26B.4E",
    "generated_at": datetime.now().isoformat(),
    "read_only": True,
    "tables": [],
    "sequences": [],
    "views": [],
    "security_definer_functions": [],
    "default_privileges": [],
    "blockers": [],
    "review_required": [],
}

roles = ["anon", "authenticated"]

with transaction.atomic():
    with connection.cursor() as cursor:
        cursor.execute("SET TRANSACTION READ ONLY")

        cursor.execute("""
            SELECT c.oid, c.relname, c.relrowsecurity
            FROM pg_class c
            JOIN pg_namespace n
              ON n.oid = c.relnamespace
            WHERE n.nspname = 'public'
              AND c.relkind IN ('r', 'p')
              AND (
                   c.relname LIKE 'accounts_%'
                OR c.relname LIKE 'assessments_%'
                OR c.relname LIKE 'auth_%'
                OR c.relname LIKE 'django_%'
              )
            ORDER BY c.relname
        """)

        tables = cursor.fetchall()

        for oid, name, rls in tables:
            entry = {
                "table": name,
                "rls_enabled": rls,
                "api_access": {},
            }

            if not rls:
                report["blockers"].append(
                    "RLS disabled: " + name
                )

            for role in roles:
                granted = []

                for privilege in [
                    "SELECT", "INSERT", "UPDATE",
                    "DELETE", "TRUNCATE",
                    "REFERENCES", "TRIGGER"
                ]:
                    cursor.execute("""
                        SELECT has_table_privilege(
                            %s, %s::oid, %s
                        )
                    """, [role, oid, privilege])

                    if cursor.fetchone()[0]:
                        granted.append(privilege)

                for privilege in [
                    "SELECT", "INSERT", "UPDATE"
                ]:
                    cursor.execute("""
                        SELECT has_any_column_privilege(
                            %s, %s::oid, %s
                        )
                    """, [role, oid, privilege])

                    if cursor.fetchone()[0]:
                        granted.append(
                            "COLUMN_" + privilege
                        )

                entry["api_access"][role] = granted

                if granted:
                    report["blockers"].append(
                        role + " access: " + name
                    )

            report["tables"].append(entry)

        cursor.execute("""
            SELECT c.oid, c.relname
            FROM pg_class c
            JOIN pg_namespace n
              ON n.oid = c.relnamespace
            WHERE n.nspname = 'public'
              AND c.relkind = 'S'
              AND (
                   c.relname LIKE 'accounts_%'
                OR c.relname LIKE 'assessments_%'
                OR c.relname LIKE 'auth_%'
                OR c.relname LIKE 'django_%'
              )
        """)

        for oid, name in cursor.fetchall():
            entry = {
                "sequence": name,
                "api_access": {},
            }

            for role in roles:
                granted = []

                for privilege in [
                    "SELECT", "USAGE", "UPDATE"
                ]:
                    cursor.execute("""
                        SELECT has_sequence_privilege(
                            %s, %s::oid, %s
                        )
                    """, [role, oid, privilege])

                    if cursor.fetchone()[0]:
                        granted.append(privilege)

                entry["api_access"][role] = granted

                if granted:
                    report["blockers"].append(
                        "Sequence access: " + name
                    )

            report["sequences"].append(entry)

        cursor.execute("""
            SELECT
                c.relname,
                has_table_privilege(
                    'anon', c.oid, 'SELECT'
                ),
                has_table_privilege(
                    'authenticated', c.oid, 'SELECT'
                )
            FROM pg_class c
            JOIN pg_namespace n
              ON n.oid = c.relnamespace
            WHERE n.nspname = 'public'
              AND c.relkind IN ('v', 'm')
        """)

        for name, anon, authenticated in cursor.fetchall():
            report["views"].append({
                "name": name,
                "anon_select": anon,
                "authenticated_select": authenticated,
            })

            if anon or authenticated:
                report["review_required"].append(
                    "API-accessible view: " + name
                )

        cursor.execute("""
            SELECT
                p.proname,
                pg_get_function_identity_arguments(p.oid),
                has_function_privilege(
                    'anon', p.oid, 'EXECUTE'
                ),
                has_function_privilege(
                    'authenticated', p.oid, 'EXECUTE'
                )
            FROM pg_proc p
            JOIN pg_namespace n
              ON n.oid = p.pronamespace
            WHERE n.nspname = 'public'
              AND p.prosecdef
        """)

        for name, signature, anon, auth in cursor.fetchall():
            report["security_definer_functions"].append({
                "name": name,
                "signature": signature,
                "anon_execute": anon,
                "authenticated_execute": auth,
            })

            if anon or auth:
                report["review_required"].append(
                    "Callable privileged function: " + name
                )

        cursor.execute("""
            SELECT
                pg_get_userbyid(d.defaclrole),
                COALESCE(n.nspname, 'GLOBAL'),
                d.defaclobjtype,
                CASE
                    WHEN a.grantee = 0 THEN 'PUBLIC'
                    ELSE pg_get_userbyid(a.grantee)
                END,
                a.privilege_type
            FROM pg_default_acl d
            LEFT JOIN pg_namespace n
              ON n.oid = d.defaclnamespace
            CROSS JOIN LATERAL
                aclexplode(d.defaclacl) a
            WHERE (
                n.nspname = 'public'
                OR d.defaclnamespace = 0
            )
            AND (
                a.grantee = 0
                OR pg_get_userbyid(a.grantee)
                   IN ('anon', 'authenticated')
            )
        """)

        for owner, schema, kind, role, privilege in cursor.fetchall():
            report["default_privileges"].append({
                "owner": owner,
                "schema": schema,
                "object_type": kind,
                "grantee": role,
                "privilege": privilege,
            })

        if report["default_privileges"]:
            report["review_required"].append(
                "Explicit default API privileges require review."
            )

        executor = MigrationExecutor(connection)

        plan = executor.migration_plan(
            executor.loader.graph.leaf_nodes()
        )

        report["pending_migrations"] = [
            migration.app_label + "." + migration.name
            for migration, backwards in plan
        ]

        if plan:
            report["blockers"].append(
                "Pending migrations remain."
            )

        transaction.set_rollback(True)

report["blocker_count"] = len(report["blockers"])

report["review_count"] = len(
    report["review_required"]
)

output = Path(args.output)

output.write_text(
    json.dumps(report, indent=2),
    encoding="utf-8",
)

print("=" * 60)
print("PRODUCTION SECURITY AUDIT")
print("=" * 60)
print("Tables:", len(report["tables"]))
print("Sequences:", len(report["sequences"]))
print("Blockers:", report["blocker_count"])
print("Items requiring review:", report["review_count"])
print("Pending migrations:", report["pending_migrations"])
print("Evidence:", output)

connection.close()

if report["blockers"]:
    raise SystemExit(1)
