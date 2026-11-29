import argparse
import hashlib
import json
import os
import sys

from copy import deepcopy
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT))

parser = argparse.ArgumentParser()

parser.add_argument("--apply", action="store_true")
parser.add_argument("--approval-hash")
parser.add_argument("--output", required=True)

args = parser.parse_args()

os.environ["DJANGO_SETTINGS_MODULE"] = (
    "config.local_settings"
)

import django

django.setup()

from django.db import connections, transaction

from config import settings as production_settings

from assessments.models import (
    AcademicProgram,
    Subject,
    Competency,
    SubjectCompetency,
    SubjectPrerequisite,
    CompetencyImpact,
)

LOCAL = "default"
REMOTE = "production_sync"

local_config = connections[LOCAL].settings_dict

if str(local_config.get("HOST")) not in {
    "localhost", "127.0.0.1", "::1"
}:
    raise SystemExit("Local database isolation failed.")

if local_config.get("NAME") != "pathimpact_local":
    raise SystemExit("Unexpected local database name.")

remote_config = deepcopy(
    production_settings.DATABASES["default"]
)

host = str(
    remote_config.get("HOST", "")
).lower()

if not host.endswith((".supabase.com", ".supabase.co")):
    raise SystemExit("Unexpected production database host.")

if str(remote_config.get("NAME", "")).startswith("test_"):
    raise SystemExit("Test database rejected.")

remote_config.setdefault(
    "OPTIONS", {}
)["sslmode"] = "require"

normalized = deepcopy(local_config)

normalized.update(remote_config)

connections.databases[REMOTE] = normalized

remote = connections[REMOTE]

MODELS = {
    "programs": AcademicProgram,
    "subjects": Subject,
    "competencies": Competency,
    "mappings": SubjectCompetency,
    "prerequisites": SubjectPrerequisite,
    "impacts": CompetencyImpact,
}

EXPECTED = {
    "programs": 10,
    "subjects": 366,
    "competencies": 1257,
    "mappings": 1257,
    "prerequisites": 307,
    "impacts": 1081,
}

PROTECTED = [
    "accounts_customuser",
    "accounts_studentprofile",
    "accounts_studentnotification",
    "accounts_studentonboarding",
    "assessments_assessmentsession",
    "assessments_assessmentresponse",
    "assessments_readinessresult",
    "assessments_reviewrecommendation",
]

def subject_key(subject):
    return (
        subject.program.code,
        subject.code,
    )

def scalar_fields(obj):
    values = {}

    for field in obj._meta.concrete_fields:
        if field.primary_key or field.is_relation:
            continue

        if getattr(field, "auto_now", False):
            continue

        if getattr(field, "auto_now_add", False):
            continue

        values[field.name] = getattr(
            obj,
            field.attname,
        )

    return values

def load_catalog(alias):
    catalog = {
        category: {}
        for category in MODELS
    }

    def add(category, key, obj):
        key = tuple(key)

        if key in catalog[category]:
            raise RuntimeError(
                "Duplicate natural key: "
                + str(key)
            )

        catalog[category][key] = obj

    for obj in AcademicProgram.objects.using(alias).all():
        add("programs", [obj.code], obj)

    for obj in Subject.objects.using(alias).select_related(
        "program"
    ).exclude(code="DB-FND"):
        add("subjects", subject_key(obj), obj)

    mappings = SubjectCompetency.objects.using(
        alias
    ).select_related(
        "subject__program",
        "competency",
    ).exclude(
        subject__code="DB-FND"
    )

    competency_ids = set()

    for obj in mappings:
        competency_ids.add(obj.competency_id)

        add(
            "mappings",
            (
                *subject_key(obj.subject),
                obj.competency.code,
            ),
            obj,
        )

    for obj in Competency.objects.using(alias).filter(
        pk__in=competency_ids
    ):
        add("competencies", [obj.code], obj)

    for obj in SubjectPrerequisite.objects.using(
        alias
    ).select_related(
        "prerequisite__program",
        "successor__program",
    ).exclude(
        prerequisite__code="DB-FND"
    ).exclude(
        successor__code="DB-FND"
    ):
        add(
            "prerequisites",
            (
                *subject_key(obj.prerequisite),
                *subject_key(obj.successor),
            ),
            obj,
        )

    for obj in CompetencyImpact.objects.using(
        alias
    ).select_related(
        "prerequisite__prerequisite__program",
        "prerequisite__successor__program",
        "subject_competency__subject__program",
        "subject_competency__competency",
    ).exclude(
        prerequisite__prerequisite__code="DB-FND"
    ).exclude(
        prerequisite__successor__code="DB-FND"
    ):
        add(
            "impacts",
            (
                *subject_key(
                    obj.prerequisite.prerequisite
                ),
                *subject_key(
                    obj.prerequisite.successor
                ),
                *subject_key(
                    obj.subject_competency.subject
                ),
                obj.subject_competency.competency.code,
            ),
            obj,
        )

    return catalog

def snapshot(catalog):
    return {
        category: [
            {
                "key": list(key),
                "fields": scalar_fields(obj),
            }
            for key, obj in sorted(records.items())
        ]
        for category, records in catalog.items()
    }

def compare(source, destination):
    report = {}

    for category in MODELS:
        left = source[category]
        right = destination[category]

        missing = sorted(
            left.keys() - right.keys()
        )

        extra = sorted(
            right.keys() - left.keys()
        )

        conflicts = []
        preserved_descriptions = []

        for key in sorted(
            left.keys() & right.keys()
        ):
            a = scalar_fields(left[key])
            b = scalar_fields(right[key])

            changed = sorted(
                field
                for field in a.keys() | b.keys()
                if a.get(field) != b.get(field)
            )

            if not changed:
                continue

            entry = {
                "key": list(key),
                "fields": changed,
            }

            if (
                category == "competencies"
                and changed == ["description"]
            ):
                preserved_descriptions.append(entry)
            else:
                conflicts.append(entry)

        report[category] = {
            "local": len(left),
            "production": len(right),
            "missing": len(missing),
            "production_only": len(extra),
            "conflicts": conflicts,
            "preserved_descriptions": (
                preserved_descriptions
            ),
            "missing_keys": [
                list(key) for key in missing
            ],
        }

    return report

def protected_counts(cursor):
    result = {}

    for name in PROTECTED:
        table = (
            '"public".'
            + remote.ops.quote_name(name)
        )

        cursor.execute(
            "SELECT COUNT(*) FROM " + table
        )

        result[name] = cursor.fetchone()[0]

    return result

def validate_source(catalog):
    for category, expected in EXPECTED.items():
        actual = len(catalog[category])

        if actual != expected:
            raise RuntimeError(
                f"Unexpected local {category}: "
                f"{actual}, expected {expected}"
            )

    graph = {}

    for key in catalog["prerequisites"]:
        source = key[:2]
        target = key[2:]

        if source == target:
            raise RuntimeError("Self prerequisite.")

        if source[0] != target[0]:
            raise RuntimeError(
                "Cross-program prerequisite."
            )

        if source not in catalog["subjects"]:
            raise RuntimeError("Missing prerequisite source.")

        if target not in catalog["subjects"]:
            raise RuntimeError("Missing prerequisite target.")

        graph.setdefault(source, set()).add(target)

    visited = set()
    active = set()

    def visit(node):
        if node in active:
            raise RuntimeError(
                "Prerequisite cycle detected."
            )

        if node in visited:
            return

        active.add(node)

        for successor in graph.get(node, set()):
            visit(successor)

        active.remove(node)
        visited.add(node)

    for node in graph:
        visit(node)

    for key, obj in catalog["impacts"].items():
        prerequisite_key = key[:4]
        mapping_key = key[4:]

        if prerequisite_key not in catalog["prerequisites"]:
            raise RuntimeError(
                "Impact prerequisite missing."
            )

        if mapping_key not in catalog["mappings"]:
            raise RuntimeError(
                "Impact competency mapping missing."
            )

        if key[:2] != key[4:6]:
            raise RuntimeError(
                "Invalid impact source."
            )

        if obj.relevance not in {1, 2, 3}:
            raise RuntimeError(
                "Invalid relevance value."
            )

def create_record(category, key, source, destination):
    obj = source[category][key]

    values = scalar_fields(obj)

    if category == "subjects":
        values["program_id"] = (
            destination["programs"][(key[0],)].pk
        )

    elif category == "mappings":
        values["subject_id"] = (
            destination["subjects"][key[:2]].pk
        )

        values["competency_id"] = (
            destination["competencies"][(key[2],)].pk
        )

    elif category == "prerequisites":
        values["prerequisite_id"] = (
            destination["subjects"][key[:2]].pk
        )

        values["successor_id"] = (
            destination["subjects"][key[2:]].pk
        )

    elif category == "impacts":
        values["prerequisite_id"] = (
            destination["prerequisites"][key[:4]].pk
        )

        values["subject_competency_id"] = (
            destination["mappings"][key[4:]].pk
        )

    created = MODELS[category].objects.using(
        REMOTE
    ).create(**values)

    destination[category][key] = created

with transaction.atomic(using=LOCAL):
    with connections[LOCAL].cursor() as cursor:
        cursor.execute(
            "SET TRANSACTION ISOLATION LEVEL "
            "REPEATABLE READ READ ONLY"
        )

    source = load_catalog(LOCAL)

    validate_source(source)

    transaction.set_rollback(
        True,
        using=LOCAL,
    )

report = {
    "phase": "26B.4C",
    "generated_at": datetime.now().isoformat(),
    "mode": "apply" if args.apply else "preview",
    "academic_data_classification": (
        "Provisional demonstration data"
    ),
    "committed": False,
    "inserted": {},
    "updated": 0,
    "deleted": 0,
}

with transaction.atomic(using=REMOTE):
    with remote.cursor() as cursor:
        if not args.apply:
            cursor.execute(
                "SET TRANSACTION ISOLATION LEVEL "
                "REPEATABLE READ READ ONLY"
            )

        cursor.execute(
            "SET LOCAL lock_timeout = '10s'"
        )

        cursor.execute(
            "SET LOCAL statement_timeout = '180s'"
        )

        if args.apply:
            lock_tables = set(PROTECTED)

            lock_tables.update(
                model._meta.db_table
                for model in MODELS.values()
            )

            for name in sorted(lock_tables):
                cursor.execute(
                    'LOCK TABLE "public".'
                    + remote.ops.quote_name(name)
                    + " IN SHARE ROW EXCLUSIVE MODE"
                )

        destination = load_catalog(REMOTE)

        initial_snapshot = snapshot(destination)

        comparison = compare(
            source,
            destination,
        )

        report["comparison"] = comparison

        report["before_counts"] = protected_counts(
            cursor
        )

        payload = {
            "source": snapshot(source),
            "destination": initial_snapshot,
        }

        approval_hash = hashlib.sha256(
            json.dumps(
                payload,
                sort_keys=True,
                default=str,
                ensure_ascii=False,
            ).encode("utf-8")
        ).hexdigest()

        report["approval_hash"] = approval_hash

        for category, result in comparison.items():
            if result["conflicts"]:
                raise RuntimeError(
                    "Unexpected conflicts in " + category
                )

            if result["production_only"]:
                raise RuntimeError(
                    "Unexpected production-only records in "
                    + category
                )

        if args.apply:
            if args.approval_hash != approval_hash:
                raise RuntimeError(
                    "Approval hash mismatch. "
                    "Generate a fresh preview."
                )

            for category in MODELS:
                missing = sorted(
                    source[category].keys()
                    - destination[category].keys()
                )

                inserted = 0

                for key in missing:
                    create_record(
                        category,
                        key,
                        source,
                        destination,
                    )

                    inserted += 1

                report["inserted"][category] = inserted

                print(
                    category,
                    "inserted:",
                    inserted,
                )

            verified = load_catalog(REMOTE)

            final_comparison = compare(
                source,
                verified,
            )

            for category, result in final_comparison.items():
                if (
                    result["missing"]
                    or result["conflicts"]
                    or result["production_only"]
                ):
                    raise RuntimeError(
                        "Final verification failed: "
                        + category
                    )

            final_snapshot = snapshot(verified)

            for category, old_records in initial_snapshot.items():
                current = {
                    tuple(record["key"]): record["fields"]
                    for record in final_snapshot[category]
                }

                for record in old_records:
                    key = tuple(record["key"])

                    if current.get(key) != record["fields"]:
                        raise RuntimeError(
                            "Existing academic record changed: "
                            + str(key)
                        )

            report["final_comparison"] = final_comparison

            report["final_catalog_counts"] = {
                category: len(records)
                for category, records in verified.items()
            }

        report["after_counts"] = protected_counts(
            cursor
        )

        if report["before_counts"] != report["after_counts"]:
            raise RuntimeError(
                "Protected student record counts changed."
            )

        if not args.apply:
            transaction.set_rollback(
                True,
                using=REMOTE,
            )

report["committed"] = bool(args.apply)

output = Path(args.output)

output.parent.mkdir(
    parents=True,
    exist_ok=True,
)

output.write_text(
    json.dumps(
        report,
        indent=2,
        ensure_ascii=False,
        default=str,
    ),
    encoding="utf-8",
)

print("=" * 65)
print("PATHIMPACT ACADEMIC SYNCHRONIZATION")
print("=" * 65)

for category, result in comparison.items():
    print(
        category.upper(),
        "| Local:", result["local"],
        "| Production:", result["production"],
        "| Missing:", result["missing"],
        "| Preserved descriptions:",
        len(result["preserved_descriptions"]),
    )

print("Approval hash:", approval_hash)
print("Existing records updated: 0")
print("Existing records deleted: 0")
print("Committed:", report["committed"])
print("Evidence:", output)

connections.close_all()
