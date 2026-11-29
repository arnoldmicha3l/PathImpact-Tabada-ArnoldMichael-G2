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
    "--output",
    required=True,
)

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

from copy import deepcopy

local = connections["default"]

local_config = local.settings_dict

if str(local_config["HOST"]) not in {
    "localhost", "127.0.0.1", "::1"
}:
    raise SystemExit(
        "Local database isolation failed."
    )

if local_config["NAME"] != "pathimpact_local":
    raise SystemExit(
        "Unexpected local database name."
    )

remote_config = deepcopy(
    production_settings.DATABASES["default"]
)

host = str(
    remote_config.get("HOST", "")
).lower()

if not host.endswith(
    (".supabase.com", ".supabase.co")
):
    raise SystemExit(
        "Unexpected production host."
    )

if str(
    remote_config.get("NAME", "")
).startswith("test_"):
    raise SystemExit(
        "Test database rejected."
    )

remote_config.setdefault(
    "OPTIONS", {}
)["sslmode"] = "require"

normalized = deepcopy(local_config)
normalized.update(remote_config)

connections.databases["production_review"] = (
    normalized
)

def subject_key(subject):
    return (
        subject.program.code,
        subject.code,
    )


def fields(obj):
    result = {}

    for field in obj._meta.concrete_fields:
        if field.primary_key:
            continue

        if field.is_relation:
            continue

        if getattr(field, "auto_now", False):
            continue

        if getattr(field, "auto_now_add", False):
            continue

        value = getattr(
            obj,
            field.attname,
        )

        result[field.name] = value

    return result


def serialize_catalog(alias):
    catalog = {
        "programs": {},
        "subjects": {},
        "competencies": {},
        "mappings": {},
        "prerequisites": {},
        "impacts": {},
    }

    def add(category, key, value):
        encoded = json.dumps(
            key,
            ensure_ascii=False,
            separators=(",", ":"),
        )

        if encoded in catalog[category]:
            raise RuntimeError(
                "Duplicate natural key: "
                + category
                + " "
                + encoded
            )

        catalog[category][encoded] = value

    with transaction.atomic(using=alias):
        with connections[alias].cursor() as cursor:
            cursor.execute(
                "SET TRANSACTION ISOLATION LEVEL "
                "REPEATABLE READ READ ONLY"
            )

            cursor.execute(
                "SET LOCAL statement_timeout = '60s'"
            )

        for obj in AcademicProgram.objects.using(
            alias
        ).order_by("code"):
            add(
                "programs",
                [obj.code],
                fields(obj),
            )

        for obj in Subject.objects.using(
            alias
        ).select_related(
            "program"
        ).exclude(
            code="DB-FND"
        ):
            add(
                "subjects",
                subject_key(obj),
                fields(obj),
            )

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
            competency_ids.add(
                obj.competency_id
            )

            add(
                "mappings",
                [
                    *subject_key(obj.subject),
                    obj.competency.code,
                ],
                fields(obj),
            )

        for obj in Competency.objects.using(
            alias
        ).filter(
            pk__in=competency_ids
        ):
            add(
                "competencies",
                [obj.code],
                fields(obj),
            )

        prerequisites = (
            SubjectPrerequisite.objects.using(
                alias
            ).select_related(
                "prerequisite__program",
                "successor__program",
            ).exclude(
                prerequisite__code="DB-FND"
            ).exclude(
                successor__code="DB-FND"
            )
        )

        for obj in prerequisites:
            add(
                "prerequisites",
                [
                    *subject_key(obj.prerequisite),
                    *subject_key(obj.successor),
                ],
                fields(obj),
            )

        impacts = CompetencyImpact.objects.using(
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
        )

        for obj in impacts:
            add(
                "impacts",
                [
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
                ],
                fields(obj),
            )

        transaction.set_rollback(
            True,
            using=alias,
        )

    return json.loads(
        json.dumps(
            catalog,
            default=str,
        )
    )


local_catalog = serialize_catalog(
    "default"
)

production_catalog = serialize_catalog(
    "production_review"
)

report = {
    "phase": "26B.3D",
    "generated_at": datetime.now().isoformat(),
    "read_only": True,
    "categories": {},
    "missing_records": {},
    "production_only_records": {},
    "conflicting_records": {},
    "academic_approval_required": True,
    "database_writes": 0,
}

for category in local_catalog:
    left = local_catalog[category]

    right = production_catalog[category]

    missing = {
        key: left[key]
        for key in sorted(
            left.keys() - right.keys()
        )
    }

    production_only = {
        key: right[key]
        for key in sorted(
            right.keys() - left.keys()
        )
    }

    conflicts = {}

    identical = 0

    for key in sorted(
        left.keys() & right.keys()
    ):
        if left[key] == right[key]:
            identical += 1
        else:
            conflicts[key] = {
                "local": left[key],
                "production": right[key],
            }

    report["categories"][category] = {
        "local": len(left),
        "production": len(right),
        "identical": identical,
        "missing": len(missing),
        "production_only": len(production_only),
        "conflicts": len(conflicts),
    }

    report["missing_records"][category] = missing

    report["production_only_records"][
        category
    ] = production_only

    report["conflicting_records"][
        category
    ] = conflicts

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
    ),
    encoding="utf-8",
)

print("=" * 65)
print("PATHIMPACT ACADEMIC RECORD COMPARISON")
print("=" * 65)

for category, row in report[
    "categories"
].items():
    print(
        category.upper(),
        "| Local:", row["local"],
        "| Production:", row["production"],
        "| Identical:", row["identical"],
        "| Missing:", row["missing"],
        "| Production-only:", row["production_only"],
        "| Conflicts:", row["conflicts"],
    )

print()
print("Student records exported: NO")
print("Database writes: NONE")
print("Academic approval required: YES")
print("Report:", output)

connections.close_all()
