import argparse
import json
import os
import sys

from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT))

parser = argparse.ArgumentParser()

parser.add_argument("--apply", action="store_true")

parser.add_argument("--output", required=True)

args = parser.parse_args()

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
os.environ["DJANGO_DEBUG"] = "False"

import django

django.setup()

from django.db import connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.recorder import MigrationRecorder

config = connection.settings_dict

host = str(config.get("HOST", "")).lower()

if connection.vendor != "postgresql":
    raise SystemExit("PostgreSQL required.")

if not host.endswith((".supabase.com", ".supabase.co")):
    raise SystemExit("Unexpected database host.")

if str(config.get("NAME", "")).startswith("test_"):
    raise SystemExit("Test database rejected.")

if config.get("OPTIONS", {}).get("sslmode") not in {
    "require", "verify-ca", "verify-full"
}:
    raise SystemExit("Encrypted connection required.")

target = (
    "accounts",
    "0004_studentonboarding_studentnotification",
)

tables = [
    "accounts_studentonboarding",
    "accounts_studentnotification",
]

protected = [
    "accounts_customuser",
    "accounts_studentprofile",
    "assessments_assessmentsession",
    "assessments_assessmentresponse",
    "assessments_readinessresult",
    "assessments_reviewrecommendation",
]

roles = ["anon", "authenticated"]

privileges = [
    "SELECT",
    "INSERT",
    "UPDATE",
    "DELETE",
    "TRUNCATE",
    "REFERENCES",
    "TRIGGER",
]

report = {
    "phase": "26B.4A",
    "generated_at": datetime.now().isoformat(),
    "mode": "apply" if args.apply else "preview",
    "migration": list(target),
    "committed": False,
    "secured_tables": [],
    "secured_sequences": [],
}

def qualified(name):
    return (
        connection.ops.quote_name("public")
        + "."
        + connection.ops.quote_name(name)
    )

def counts(cursor):
    result = {}

    for name in protected:
        cursor.execute(
            "SELECT COUNT(*) FROM " + qualified(name)
        )

        result[name] = cursor.fetchone()[0]

    return result

with transaction.atomic():
    with connection.cursor() as cursor:
        if not args.apply:
            cursor.execute("SET TRANSACTION READ ONLY")

        cursor.execute("SET LOCAL lock_timeout = '10s'")

        cursor.execute(
            "SET LOCAL statement_timeout = '120s'"
        )

        executor = MigrationExecutor(connection)

        if target not in executor.loader.graph.nodes:
            raise RuntimeError(
                "Expected notification migration not found."
            )

        plan = executor.migration_plan(
            executor.loader.graph.leaf_nodes()
        )

        pending = [
            (
                migration.app_label,
                migration.name,
                backwards,
            )
            for migration, backwards in plan
        ]

        report["pending_migrations"] = pending

        unexpected = [
            item for item in pending
            if item != (*target, False)
        ]

        if unexpected:
            raise RuntimeError(
                "Unexpected pending migrations: "
                + str(unexpected)
            )

        if args.apply:
            for name in sorted(protected):
                cursor.execute(
                    "LOCK TABLE "
                    + qualified(name)
                    + " IN SHARE ROW EXCLUSIVE MODE"
                )

        report["before_counts"] = counts(cursor)

        if args.apply:
            if pending:
                executor.migrate([target])

            applied = MigrationRecorder(
                connection
            ).applied_migrations()

            if target not in applied:
                raise RuntimeError(
                    "Migration was not recorded."
                )

            for name in tables:
                table = qualified(name)

                cursor.execute(
                    "REVOKE ALL PRIVILEGES ON TABLE "
                    + table
                    + " FROM anon, authenticated, PUBLIC"
                )

                cursor.execute(
                    "ALTER TABLE "
                    + table
                    + " ENABLE ROW LEVEL SECURITY"
                )

                cursor.execute("""
                    SELECT relrowsecurity
                    FROM pg_class
                    WHERE oid = to_regclass(%s)
                """, [table])

                row = cursor.fetchone()

                if not row or not row[0]:
                    raise RuntimeError(
                        "RLS verification failed: " + name
                    )

                for role in roles:
                    for privilege in privileges:
                        cursor.execute("""
                            SELECT has_table_privilege(
                                %s,
                                to_regclass(%s),
                                %s
                            )
                        """, [role, table, privilege])

                        if cursor.fetchone()[0]:
                            raise RuntimeError(
                                "Unexpected table access."
                            )

                    for privilege in [
                        "SELECT", "INSERT", "UPDATE"
                    ]:
                        cursor.execute("""
                            SELECT has_any_column_privilege(
                                %s,
                                to_regclass(%s),
                                %s
                            )
                        """, [role, table, privilege])

                        if cursor.fetchone()[0]:
                            raise RuntimeError(
                                "Unexpected column access."
                            )

                report["secured_tables"].append(name)

                cursor.execute("""
                    SELECT pg_get_serial_sequence(
                        %s, 'id'
                    )
                """, [table])

                sequence = cursor.fetchone()[0]

                if sequence:
                    cursor.execute("""
                        SELECT n.nspname, c.relname
                        FROM pg_class c
                        JOIN pg_namespace n
                          ON n.oid = c.relnamespace
                        WHERE c.oid = to_regclass(%s)
                    """, [sequence])

                    schema, seqname = cursor.fetchone()

                    if schema != "public":
                        raise RuntimeError(
                            "Unexpected sequence schema."
                        )

                    seq = qualified(seqname)

                    cursor.execute(
                        "REVOKE ALL PRIVILEGES ON SEQUENCE "
                        + seq
                        + " FROM anon, authenticated, PUBLIC"
                    )

                    for role in roles:
                        for privilege in [
                            "SELECT", "USAGE", "UPDATE"
                        ]:
                            cursor.execute("""
                                SELECT has_sequence_privilege(
                                    %s,
                                    to_regclass(%s),
                                    %s
                                )
                            """, [role, seq, privilege])

                            if cursor.fetchone()[0]:
                                raise RuntimeError(
                                    "Unexpected sequence access."
                                )

                    report["secured_sequences"].append(
                        seqname
                    )

        report["after_counts"] = counts(cursor)

        if report["before_counts"] != report["after_counts"]:
            raise RuntimeError(
                "Protected record counts changed."
            )

        if not args.apply:
            transaction.set_rollback(True)

report["committed"] = bool(args.apply)

output = Path(args.output)

output.parent.mkdir(
    parents=True,
    exist_ok=True,
)

output.write_text(
    json.dumps(report, indent=2),
    encoding="utf-8",
)

print(json.dumps(report, indent=2))

connection.close()
