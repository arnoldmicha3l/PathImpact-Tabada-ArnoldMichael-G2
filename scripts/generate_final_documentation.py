from pathlib import Path
from datetime import datetime
from collections import Counter
import ast
import hashlib
import importlib.metadata
import json
import os
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT))

os.environ["DJANGO_SETTINGS_MODULE"] = "config.local_settings"

import django

django.setup()

from django.apps import apps
from django.conf import settings
from django.db import connection
from django.db.models import Count
from django.db.migrations.executor import MigrationExecutor
from django.urls import get_resolver, URLPattern, URLResolver
from django.core.management import get_commands

OUTPUT = ROOT / "docs" / "final" / "generated"

OUTPUT.mkdir(parents=True, exist_ok=True)

APP_LABELS = {"accounts", "assessments"}

GENERATED = []


def verify_local_database():
    config = connection.settings_dict

    if str(config.get("HOST")) not in {
        "localhost", "127.0.0.1", "::1",
    }:
        raise RuntimeError(
            "Documentation generation requires local PostgreSQL."
        )

    if str(config.get("NAME")) != "pathimpact_local":
        raise RuntimeError(
            "Unexpected database name."
        )

    if connection.vendor != "postgresql":
        raise RuntimeError(
            "Unexpected database engine."
        )


def escape(value):
    if value is None:
        return "-"

    return (
        str(value)
        .replace("|", "\\|")
        .replace("\r", "")
        .replace("\n", " ")
    )


def table(headers, rows):
    lines = [
        "| " + " | ".join(
            escape(item) for item in headers
        ) + " |",
        "| " + " | ".join(
            "---" for _ in headers
        ) + " |",
    ]

    for row in rows:
        lines.append(
            "| " + " | ".join(
                escape(item) for item in row
            ) + " |"
        )

    return "\n".join(lines)


def write_document(filename, content):
    path = OUTPUT / filename

    path.write_text(
        content.strip() + "\n",
        encoding="utf-8",
    )

    GENERATED.append(filename)

    print("[GENERATED]", path.relative_to(ROOT))


def git_output(*args):
    return subprocess.check_output(
        ["git", *args],
        cwd=ROOT,
        stderr=subprocess.DEVNULL,
    ).decode("utf-8", errors="replace").strip()


def source_files():
    filenames = subprocess.check_output([
        "git",
        "ls-files",
        "--cached",
        "--others",
        "--exclude-standard",
        "-z",
    ], cwd=ROOT).decode("utf-8").split("\0")

    result = []

    for filename in sorted(set(filenames)):
        if not filename:
            continue

        relative = Path(filename)

        if any(
            part.lower().startswith(".env")
            for part in relative.parts
        ) and relative.name != ".env.example":
            continue

        if relative.suffix.lower() in {
            ".pem", ".key", ".p12", ".pfx",
            ".sql", ".dump", ".sqlite3",
        }:
            continue

        if relative.parts[:2] == ("docs", "final"):
            continue

        path = ROOT / relative

        if path.is_file() and not path.is_symlink():
            result.append(path)

    return result


def generate_database_dictionary():
    lines = [
        "# Database Dictionary",
        "",
        "Generated from Django model metadata.",
        "",
        "This document describes application models, not private records.",
        "",
    ]

    models = sorted(
        [
            model
            for model in apps.get_models()
            if model._meta.app_label in APP_LABELS
        ],
        key=lambda model: model._meta.label_lower,
    )

    summary = []

    for model in models:
        meta = model._meta

        summary.append([
            meta.label,
            meta.db_table,
            len(meta.concrete_fields),
        ])

    lines.extend([
        "## Model inventory",
        "",
        table(
            ["Model", "Database table", "Concrete fields"],
            summary,
        ),
        "",
    ])

    for model in models:
        meta = model._meta

        lines.extend([
            f"## {meta.label}",
            "",
            f"Database table: `{meta.db_table}`",
            "",
        ])

        rows = []

        for field in meta.concrete_fields:
            relation = "-"

            if field.is_relation and field.related_model:
                relation = field.related_model._meta.label

            delete_behavior = "-"

            if field.is_relation:
                handler = getattr(
                    field.remote_field,
                    "on_delete",
                    None,
                )

                if handler:
                    delete_behavior = getattr(
                        handler,
                        "__name__",
                        str(handler),
                    )

            attributes = []

            if field.primary_key:
                attributes.append("Primary key")

            if field.unique:
                attributes.append("Unique")

            if field.db_index:
                attributes.append("Indexed")

            if field.max_length:
                attributes.append(
                    f"Max length: {field.max_length}"
                )

            if hasattr(field, "max_digits"):
                attributes.append(
                    f"Digits: {field.max_digits}"
                )

            if hasattr(field, "decimal_places"):
                attributes.append(
                    f"Decimals: {field.decimal_places}"
                )

            rows.append([
                field.name,
                field.column,
                field.get_internal_type(),
                "Yes" if field.null else "No",
                "Yes" if field.blank else "No",
                relation,
                delete_behavior,
                "; ".join(attributes) or "-",
            ])

        lines.extend([
            table([
                "Field",
                "Column",
                "Type",
                "Nullable",
                "Blank allowed",
                "Related model",
                "On delete",
                "Attributes",
            ], rows),
            "",
            "### Constraints",
            "",
        ])

        if meta.constraints:
            for constraint in meta.constraints:
                lines.append(
                    f"- `{constraint.name}`: "
                    f"{type(constraint).__name__}"
                )
        else:
            lines.append(
                "No additional Meta.constraints declared."
            )

        if meta.unique_together:
            lines.append(
                f"- Unique together: {meta.unique_together}"
            )

        lines.extend(["", "### Field choices", ""])

        choices_found = False

        for field in meta.concrete_fields:
            if field.choices:
                choices_found = True

                lines.append(f"**{field.name}**")

                for value, label in field.flatchoices:
                    lines.append(
                        f"- `{value}`: {label}"
                    )

                lines.append("")

        if not choices_found:
            lines.extend([
                "No explicit field choices.",
                "",
            ])

    write_document(
        "DATABASE_DICTIONARY.md",
        "\n".join(lines),
    )

    return models


def generate_relationship_diagram(models):
    def identifier(model):
        return re.sub(
            r"[^A-Za-z0-9_]",
            "_",
            model._meta.label,
        )

    lines = [
        "# Entity Relationship Diagram",
        "",
        "Generated from declared Django foreign-key and "
        "one-to-one relationships.",
        "",
        "```mermaid",
        "erDiagram",
    ]

    relationships = []

    for model in models:
        model_name = identifier(model)

        lines.append(f"    {model_name} {{")

        for field in model._meta.concrete_fields:
            field_type = re.sub(
                r"[^A-Za-z0-9_]",
                "",
                field.get_internal_type(),
            )

            suffix = ""

            if field.primary_key:
                suffix = " PK"
            elif field.is_relation:
                suffix = " FK"

            lines.append(
                f"        {field_type} "
                f"{field.name}{suffix}"
            )

        lines.append("    }")

        for field in model._meta.concrete_fields:
            if not field.is_relation:
                continue

            related = field.related_model

            if not related:
                continue

            parent = identifier(related)

            parent_cardinality = (
                "o|" if field.null else "||"
            )

            child_cardinality = (
                "o|" if field.unique else "o{"
            )

            relationships.append(
                f"    {parent} "
                f"{parent_cardinality}--"
                f"{child_cardinality} "
                f"{model_name} : {field.name}"
            )

    lines.extend(sorted(set(relationships)))

    lines.extend([
        "```",
        "",
        "The diagram represents declared model relationships. "
        "Application-level business rules are documented separately.",
    ])

    write_document(
        "ENTITY_RELATIONSHIP_DIAGRAM.md",
        "\n".join(lines),
    )


def generate_routes():
    rows = []

    def walk(patterns, prefix="", namespaces=()):
        for pattern in patterns:
            route = prefix + str(pattern.pattern)

            if isinstance(pattern, URLResolver):
                next_namespaces = namespaces

                if pattern.namespace:
                    next_namespaces += (
                        pattern.namespace,
                    )

                walk(
                    pattern.url_patterns,
                    route,
                    next_namespaces,
                )

            elif isinstance(pattern, URLPattern):
                callback = pattern.callback

                view = (
                    getattr(
                        callback,
                        "__module__",
                        "",
                    )
                    + "."
                    + getattr(
                        callback,
                        "__qualname__",
                        getattr(
                            callback,
                            "__name__",
                            type(callback).__name__,
                        ),
                    )
                )

                name = ":".join(
                    namespaces
                    + ((pattern.name or "-"),)
                )

                rows.append([
                    "/" + route.lstrip("/"),
                    name,
                    view,
                ])

    walk(get_resolver().url_patterns)

    content = [
        "# Application Route Reference",
        "",
        "Generated from the actual Django URL configuration.",
        "",
        "The presence of a route does not imply public access. "
        "Authentication, permissions and HTTP methods are enforced "
        "by the associated views.",
        "",
        f"Registered URL patterns: {len(rows)}",
        "",
        table(
            ["URL pattern", "Route name", "View"],
            rows,
        ),
    ]

    write_document(
        "ROUTE_REFERENCE.md",
        "\n".join(content),
    )

    return len(rows)


def generate_source_inventory(files):
    rows = []

    counts = Counter()

    for path in files:
        relative = path.relative_to(ROOT).as_posix()

        extension = path.suffix.lower() or "(none)"

        counts[extension] += 1

        rows.append([
            relative,
            extension,
            path.stat().st_size,
            hashlib.sha256(
                path.read_bytes()
            ).hexdigest(),
        ])

    content = [
        "# Technical Source Inventory",
        "",
        "Environment files, common private-key formats and "
        "database dumps are excluded.",
        "",
        "Generated documentation is excluded to avoid "
        "self-referencing file hashes.",
        "",
        f"Files inventoried: {len(files)}",
        "",
        "## File type summary",
        "",
        table(
            ["File type", "Count"],
            sorted(counts.items()),
        ),
        "",
        "## Source files",
        "",
        table(
            ["File", "Type", "Bytes", "SHA-256"],
            rows,
        ),
    ]

    write_document(
        "SOURCE_INVENTORY.md",
        "\n".join(content),
    )

    return dict(counts)


def generate_test_inventory(files):
    rows = []

    total = 0

    for path in files:
        if path.suffix != ".py":
            continue

        if not (
            path.name == "tests.py"
            or path.name.startswith("test_")
        ):
            continue

        if not any(
            part in APP_LABELS
            for part in path.relative_to(ROOT).parts
        ):
            continue

        tree = ast.parse(
            path.read_text(encoding="utf-8-sig")
        )

        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue

            methods = [
                method.name
                for method in node.body
                if isinstance(
                    method,
                    (ast.FunctionDef, ast.AsyncFunctionDef),
                )
                and method.name.startswith("test")
            ]

            if not methods:
                continue

            total += len(methods)

            rows.append([
                path.relative_to(ROOT).as_posix(),
                node.name,
                len(methods),
            ])

    write_document(
        "TEST_INVENTORY.md",
        "\n".join([
            "# Automated Test Inventory",
            "",
            f"Statically identified test methods: {total}",
            "",
            "This count is based on source inspection. "
            "Actual test discovery and execution logs remain "
            "the authoritative evidence of test results.",
            "",
            table(
                ["File", "Test class", "Test methods"],
                rows,
            ),
        ]),
    )

    return total


def generate_dependencies():
    requirements = ROOT / "requirements.txt"

    declared = []

    if requirements.is_file():
        for line in requirements.read_text(
            encoding="utf-8-sig"
        ).splitlines():
            line = line.strip()

            if not line or line.startswith("#"):
                continue

            match = re.match(
                r"^([A-Za-z0-9_.-]+)"
                r"(?:\[[^\]]+\])?"
                r"\s*(?=[<>=!~;]|$)",
                line,
            )

            if not match:
                declared.append([
                    "Nonstandard requirement",
                    "Inspect requirements.txt",
                    "Not evaluated",
                ])

                continue

            name = match.group(1)

            try:
                installed = (
                    importlib.metadata.version(name)
                )
            except importlib.metadata.PackageNotFoundError:
                installed = "Not installed"

            declared.append([
                name,
                line,
                installed,
            ])

    write_document(
        "DEPENDENCY_INVENTORY.md",
        "\n".join([
            "# Dependency Inventory",
            "",
            f"Python: {sys.version.split()[0]}",
            "",
            f"Django: {django.get_version()}",
            "",
            f"Database engine: {connection.vendor}",
            "",
            "## Declared project dependencies",
            "",
            table(
                ["Package", "Requirement", "Installed version"],
                declared,
            ),
            "",
            "Use requirements.txt for installation. "
            "Do not replace pinned requirements with "
            "unreviewed package upgrades.",
        ]),
    )


def generate_migrations():
    executor = MigrationExecutor(connection)

    executor.loader.check_consistent_history(
        connection
    )

    applied = executor.loader.applied_migrations

    rows = []

    for app_label, migration in sorted(
        executor.loader.disk_migrations
    ):
        if app_label not in APP_LABELS:
            continue

        rows.append([
            app_label,
            migration,
            "Applied"
            if (app_label, migration) in applied
            else "Pending",
        ])

    pending = executor.migration_plan(
        executor.loader.graph.leaf_nodes()
    )

    write_document(
        "MIGRATION_INVENTORY.md",
        "\n".join([
            "# Migration Inventory",
            "",
            "Database: local PostgreSQL.",
            "",
            f"Pending migration operations: {len(pending)}",
            "",
            table(
                ["Application", "Migration", "Local status"],
                rows,
            ),
            "",
            "Production migration status must be "
            "verified separately.",
        ]),
    )

    return len(pending)


def generate_academic_coverage():
    from assessments.models import (
        AcademicProgram,
        Subject,
        SubjectCompetency,
        SubjectPrerequisite,
        CompetencyImpact,
    )

    rows = []

    totals = Counter()

    for program in AcademicProgram.objects.order_by("code"):
        subjects = Subject.objects.filter(
            program=program
        ).exclude(
            code="DB-FND"
        )

        subject_count = subjects.count()

        assessable = subjects.annotate(
            mapping_count=Count(
                "subjectcompetency",
                distinct=True,
            )
        ).filter(
            mapping_count__gt=0
        ).count()

        mappings = SubjectCompetency.objects.filter(
            subject__in=subjects
        ).count()

        prerequisites = SubjectPrerequisite.objects.filter(
            prerequisite__in=subjects,
            successor__in=subjects,
        ).count()

        impacts = CompetencyImpact.objects.filter(
            prerequisite__prerequisite__in=subjects,
            prerequisite__successor__in=subjects,
        ).count()

        classification = (
            "BSIT curriculum reference"
            if program.code.upper() == "BSIT"
            else "Program catalog; academic validation required"
        )

        rows.append([
            program.code,
            program.name,
            subject_count,
            assessable,
            mappings,
            prerequisites,
            impacts,
            classification,
        ])

        totals["programs"] += 1
        totals["subjects"] += subject_count
        totals["assessable"] += assessable
        totals["mappings"] += mappings
        totals["prerequisites"] += prerequisites
        totals["impacts"] += impacts

    write_document(
        "ACADEMIC_COVERAGE.md",
        "\n".join([
            "# Academic Catalog Coverage",
            "",
            "Read-only counts from local PostgreSQL.",
            "",
            table([
                "Program",
                "Name",
                "Subjects",
                "Assessable",
                "Mappings",
                "Prerequisites",
                "Impacts",
                "Classification",
            ], rows),
            "",
            "## Totals",
            "",
            table(
                ["Metric", "Count"],
                sorted(totals.items()),
            ),
            "",
            "Assessable means a subject has at least one "
            "competency mapping. It does not establish "
            "academic validation or enrollment eligibility.",
            "",
            "The legacy DB-FND subject is excluded "
            "from these active catalog counts.",
            "",
            "Elective alternatives are catalog entries, "
            "not additional required graduation units.",
        ]),
    )

    return dict(totals)


def generate_management_commands():
    rows = []

    for name, application in sorted(
        get_commands().items()
    ):
        if application not in APP_LABELS:
            continue

        rows.append([
            name,
            application,
            f"python manage.py {name} --help",
        ])

    write_document(
        "MANAGEMENT_COMMANDS.md",
        "\n".join([
            "# Project Management Commands",
            "",
            "Generated from Django command discovery.",
            "",
            "Review command help before execution. "
            "Some commands modify academic reference data.",
            "",
            table(
                ["Command", "Application", "Help command"],
                rows,
            ),
        ]),
    )


def generate_architecture_inventory(files):
    rows = []

    for path in files:
        relative = path.relative_to(ROOT)

        if relative.suffix != ".py":
            continue

        if relative.parts[0] not in {
            "accounts",
            "assessments",
            "config",
        }:
            continue

        if (
            "migrations" in relative.parts
            or path.name.startswith("test")
            or "__pycache__" in relative.parts
        ):
            continue

        tree = ast.parse(
            path.read_text(encoding="utf-8-sig")
        )

        functions = [
            node.name
            for node in tree.body
            if isinstance(
                node,
                (ast.FunctionDef, ast.AsyncFunctionDef),
            )
            and not node.name.startswith("_")
        ]

        classes = [
            node.name
            for node in tree.body
            if isinstance(node, ast.ClassDef)
            and not node.name.startswith("_")
        ]

        if functions or classes:
            rows.append([
                relative.as_posix(),
                ", ".join(functions) or "-",
                ", ".join(classes) or "-",
            ])

    write_document(
        "MODULE_REFERENCE.md",
        "\n".join([
            "# Application Module Reference",
            "",
            "Generated from top-level Python declarations.",
            "",
            table(
                ["Module", "Functions", "Classes"],
                rows,
            ),
        ]),
    )


def main():
    verify_local_database()

    files = source_files()

    models = generate_database_dictionary()

    generate_relationship_diagram(models)

    route_count = generate_routes()

    file_counts = generate_source_inventory(files)

    test_count = generate_test_inventory(files)

    generate_dependencies()

    pending_migrations = generate_migrations()

    academic_coverage = generate_academic_coverage()

    generate_management_commands()

    generate_architecture_inventory(files)

    manifest = {
        "project": "PathImpact",
        "phase": "26A",
        "generated_at": datetime.now().isoformat(),
        "branch": git_output(
            "branch",
            "--show-current",
        ),
        "base_commit": git_output(
            "rev-parse",
            "HEAD",
        ),
        "working_tree_dirty": bool(
            git_output("status", "--porcelain")
        ),
        "python": sys.version.split()[0],
        "django": django.get_version(),
        "database": "Local PostgreSQL",
        "models": len(models),
        "routes": route_count,
        "source_files": len(files),
        "file_types": file_counts,
        "static_test_methods": test_count,
        "pending_migrations": pending_migrations,
        "academic_coverage": academic_coverage,
        "generated_documents": GENERATED,
        "database_records_modified": 0,
    }

    (OUTPUT / "TECHNICAL_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8",
    )

    print()
    print("=" * 65)
    print("PATHIMPACT TECHNICAL DOCUMENTATION GENERATED")
    print("=" * 65)

    print("Application models:", len(models))
    print("Registered routes:", route_count)
    print("Source files:", len(files))
    print("Static test methods:", test_count)
    print("Pending migrations:", pending_migrations)
    print("Academic programs:", academic_coverage.get("programs", 0))
    print("Assessable subjects:", academic_coverage.get("assessable", 0))
    print("Documents generated:", len(GENERATED) + 1)
    print("Database records modified: 0")

    if pending_migrations:
        raise SystemExit(
            "Documentation generated, but local migrations remain pending."
        )


if __name__ == "__main__":
    main()
