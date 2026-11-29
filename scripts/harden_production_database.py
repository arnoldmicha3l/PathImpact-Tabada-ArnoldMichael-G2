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
    "--apply",
    action="store_true",
)

parser.add_argument(
    "--output",
    required=True,
)

args = parser.parse_args()

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
os.environ["DJANGO_DEBUG"] = "False"

import django

django.setup()

from django.db import connection, transaction

config = connection.settings_dict

host = str(config.get("HOST", "")).lower()

if connection.vendor != "postgresql":
    raise SystemExit("PostgreSQL required.")

if not host.endswith(
    (".supabase.com", ".supabase.co")
):
    raise SystemExit(
        "Unexpected production database host."
    )

if str(config.get("NAME", "")).startswith("test_"):
    raise SystemExit("Test database rejected.")

if config.get("OPTIONS", {}).get("sslmode") not in {
    "require", "verify-ca", "verify-full"
}:
    raise SystemExit(
        "Encrypted database connection required."
    )

report = {
    "phase": "26B.3A",
    "generated_at": datetime.now().isoformat(),
    "mode": "apply" if args.apply else "preview",
    "tables": [],
    "sequences": [],
    "statements": [],
    "committed": False,
}

roles = [
    "anon",
    "authenticated",
]

privileges = [
    "SELECT",
    "INSERT",
    "UPDATE",
    "DELETE",
    "TRUNCATE",
    "REFERENCES",
    "TRIGGER",
]

protected_tables = [
    "accounts_customuser",
    "accounts_studentprofile",
    "assessments_assessmentsession",
    "assessments_assessmentresponse",
]

def qualified(schema, name):
    quote = connection.ops.quote_name
    return quote(schema) + "." + quote(name)


def inspect_table(cursor, schema, name):
    full_name = qualified(schema, name)

    cursor.execute("""
        SELECT relrowsecurity, relforcerowsecurity
        FROM pg_class
        WHERE oid = to_regclass(%s)
    """, [full_name])

    row = cursor.fetchone()

    result = {
        "rls_enabled": bool(row[0]),
        "rls_forced": bool(row[1]),
        "grants": {},
    }

    for role in roles:
        allowed = []

        for privilege in privileges:
            cursor.execute("""
                SELECT has_table_privilege(
                    %s,
                    to_regclass(%s),
                    %s
                )
            """, [
                role,
                full_name,
                privilege,
            ])

            if cursor.fetchone()[0]:
                allowed.append(privilege)

        result["grants"][role] = allowed

    return result


def count_records(cursor, tables):
    counts = {}

    for schema, name in tables:
        cursor.execute(
            "SELECT COUNT(*) FROM "
            + qualified(schema, name)
        )

        counts[name] = cursor.fetchone()[0]

    return counts


with transaction.atomic():
    with connection.cursor() as cursor:
        if not args.apply:
            cursor.execute(
                "SET TRANSACTION READ ONLY"
            )

        cursor.execute(
            "SET LOCAL lock_timeout = '5s'"
        )

        cursor.execute(
            "SET LOCAL statement_timeout = '60s'"
        )

        cursor.execute("""
            SELECT current_user, rolsuper, rolbypassrls
            FROM pg_roles
            WHERE rolname = current_user
        """)

        current_role, superuser, bypass_rls = (
            cursor.fetchone()
        )

        if current_role in roles:
            raise RuntimeError(
                "Django is connected using an API role."
            )

        cursor.execute("""
            SELECT
                n.nspname,
                c.relname,
                pg_get_userbyid(c.relowner)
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

        discovered = cursor.fetchall()

        tables = [
            (schema, name)
            for schema, name, owner in discovered
        ]

        if not all(
            name in {table[1] for table in tables}
            for name in protected_tables
        ):
            raise RuntimeError(
                "Expected PathImpact tables not found."
            )

        for schema, name, owner in discovered:
            if not (
                superuser
                or bypass_rls
                or owner == current_role
            ):
                raise RuntimeError(
                    "RLS compatibility requires review: "
                    + name
                )

        if args.apply:
            for schema, name in tables:
                cursor.execute(
                    "LOCK TABLE "
                    + qualified(schema, name)
                    + " IN SHARE ROW EXCLUSIVE MODE"
                )

        before_counts = count_records(
            cursor,
            tables,
        )

        report["before_counts"] = before_counts

        for schema, name in tables:
            full_name = qualified(schema, name)

            before = inspect_table(
                cursor,
                schema,
                name,
            )

            statements = [
                (
                    "REVOKE ALL PRIVILEGES ON TABLE "
                    + full_name
                    + " FROM anon, authenticated, PUBLIC"
                ),
                (
                    "ALTER TABLE "
                    + full_name
                    + " ENABLE ROW LEVEL SECURITY"
                ),
            ]

            report["statements"].extend(
                statements
            )

            entry = {
                "table": name,
                "before": before,
                "after": None,
            }

            if args.apply:
                for statement in statements:
                    cursor.execute(statement)

                after = inspect_table(
                    cursor,
                    schema,
                    name,
                )

                if not after["rls_enabled"]:
                    raise RuntimeError(
                        "RLS verification failed: "
                        + name
                    )

                if any(after["grants"].values()):
                    raise RuntimeError(
                        "Effective API privileges remain: "
                        + name
                    )

                for role in roles:
                    cursor.execute("""
                        SELECT
                            has_any_column_privilege(
                                %s,
                                to_regclass(%s),
                                'SELECT'
                            )
                            OR
                            has_any_column_privilege(
                                %s,
                                to_regclass(%s),
                                'INSERT'
                            )
                            OR
                            has_any_column_privilege(
                                %s,
                                to_regclass(%s),
                                'UPDATE'
                            )
                    """, [
                        role, full_name,
                        role, full_name,
                        role, full_name,
                    ])

                    if cursor.fetchone()[0]:
                        raise RuntimeError(
                            "Column privileges remain: "
                            + name
                        )

                entry["after"] = after

            report["tables"].append(entry)

        cursor.execute("""
            SELECT DISTINCT
                sn.nspname,
                s.relname
            FROM pg_class s
            JOIN pg_namespace sn
              ON sn.oid = s.relnamespace
            JOIN pg_depend d
              ON d.objid = s.oid
            JOIN pg_class t
              ON t.oid = d.refobjid
            JOIN pg_namespace tn
              ON tn.oid = t.relnamespace
            WHERE s.relkind = 'S'
              AND d.deptype IN ('a', 'i')
              AND tn.nspname = 'public'
              AND (
                    t.relname LIKE 'accounts_%'
                 OR t.relname LIKE 'assessments_%'
                 OR t.relname LIKE 'auth_%'
                 OR t.relname LIKE 'django_%'
              )
            ORDER BY s.relname
        """)

        sequences = cursor.fetchall()

        for schema, name in sequences:
            full_name = qualified(schema, name)

            statement = (
                "REVOKE ALL PRIVILEGES ON SEQUENCE "
                + full_name
                + " FROM anon, authenticated, PUBLIC"
            )

            report["statements"].append(
                statement
            )

            if args.apply:
                cursor.execute(statement)

                for role in roles:
                    for privilege in [
                        "USAGE",
                        "SELECT",
                        "UPDATE",
                    ]:
                        cursor.execute("""
                            SELECT has_sequence_privilege(
                                %s,
                                to_regclass(%s),
                                %s
                            )
                        """, [
                            role,
                            full_name,
                            privilege,
                        ])

                        if cursor.fetchone()[0]:
                            raise RuntimeError(
                                "Sequence privileges remain: "
                                + name
                            )

            report["sequences"].append(name)

        after_counts = count_records(
            cursor,
            tables,
        )

        report["after_counts"] = after_counts

        if before_counts != after_counts:
            raise RuntimeError(
                "Unexpected record count change."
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

sql_path = output.with_suffix(".sql")

sql_path.write_text(
    "BEGIN;\n\n"
    + ";\n\n".join(report["statements"])
    + ";\n\nCOMMIT;\n",
    encoding="utf-8",
)

print("=" * 65)
print("PATHIMPACT PRODUCTION DATABASE SECURITY")
print("=" * 65)
print("Mode:", report["mode"])
print("Tables reviewed:", len(report["tables"]))
print("Sequences reviewed:", len(report["sequences"]))
print("Existing records preserved: YES")
print("Changes committed:", report["committed"])
print("Report:", output)
print("SQL review:", sql_path)

connection.close()
