from pathlib import Path
from datetime import datetime
import argparse
import json

parser = argparse.ArgumentParser()

parser.add_argument("--local", required=True)

parser.add_argument("--production", required=True)

parser.add_argument("--output", required=True)

args = parser.parse_args()


def load_report(path):
    return json.loads(
        Path(path).read_text(
            encoding="utf-8-sig"
        )
    )


local = load_report(args.local)

production = load_report(args.production)

if local.get("target") != "local":
    raise SystemExit(
        "Invalid local audit report."
    )

if production.get("target") != "production":
    raise SystemExit(
        "Invalid production audit report."
    )

if not (
    local.get("read_only")
    and production.get("read_only")
):
    raise SystemExit(
        "Reports must originate from read-only audits."
    )

local_programs = {
    row["code"]: row
    for row in local["academic_programs"]
}

production_programs = {
    row["code"]: row
    for row in production["academic_programs"]
}

metrics = [
    "subjects",
    "assessable",
    "mappings",
    "prerequisites",
    "impacts",
]

comparison = []

for code in sorted(
    set(local_programs)
    | set(production_programs)
):
    left = local_programs.get(code, {})

    right = production_programs.get(code, {})

    differences = {}

    for metric in metrics:
        local_count = left.get(metric, 0)

        production_count = right.get(metric, 0)

        differences[metric] = {
            "local": local_count,
            "production": production_count,
            "difference": (
                local_count - production_count
            ),
        }

    if code not in production_programs:
        status = "Missing from production"

    elif code not in local_programs:
        status = "Production-only program"

    elif any(
        item["difference"] != 0
        for item in differences.values()
    ):
        status = "Coverage differs"

    else:
        status = "Counts match; content review required"

    comparison.append({
        "code": code,
        "name": (
            left.get("name")
            or right.get("name")
        ),
        "status": status,
        "metrics": differences,
    })

local_tables = {
    row["table"]: row
    for row in local["tables"]
}

production_tables = {
    row["table"]: row
    for row in production["tables"]
}

table_comparison = []

for name in sorted(
    set(local_tables)
    | set(production_tables)
):
    table_comparison.append({
        "table": name,
        "local_exists": local_tables.get(
            name, {}
        ).get(
            "exists", False
        ),
        "production_exists": production_tables.get(
            name, {}
        ).get(
            "exists", False
        ),
        "local_records": local_tables.get(
            name, {}
        ).get(
            "record_count"
        ),
        "production_records": production_tables.get(
            name, {}
        ).get(
            "record_count"
        ),
    })

missing_programs = [
    row["code"]
    for row in comparison
    if row["code"] not in production_programs
]

changed_programs = [
    row["code"]
    for row in comparison
    if row["status"] == "Coverage differs"
]

production_only = [
    row["code"]
    for row in comparison
    if row["status"] == "Production-only program"
]

missing_tables = [
    row["table"]
    for row in table_comparison
    if row["local_exists"]
    and not row["production_exists"]
]

result = {
    "project": "PathImpact",
    "phase": "26B.2",
    "generated_at": datetime.now().isoformat(),
    "local_program_count": len(local_programs),
    "production_program_count": len(
        production_programs
    ),
    "missing_production_programs": missing_programs,
    "programs_with_different_coverage": changed_programs,
    "production_only_programs": production_only,
    "missing_production_tables": missing_tables,
    "production_pending_migrations": production[
        "migration_plan"
    ],
    "production_blockers": production[
        "blockers"
    ],
    "production_review_items": production[
        "security_review"
    ],
    "program_comparison": comparison,
    "table_comparison": table_comparison,
    "database_writes": 0,
    "synchronization_authorized": False,
}

output = Path(args.output)

output.parent.mkdir(
    parents=True,
    exist_ok=True,
)

output.write_text(
    json.dumps(result, indent=2),
    encoding="utf-8",
)

lines = [
    "# PathImpact Production Comparison",
    "",
    "Read-only comparison of local and production databases.",
    "",
    "## Summary",
    "",
    f"- Local programs: {len(local_programs)}",
    f"- Production programs: {len(production_programs)}",
    f"- Missing production programs: {len(missing_programs)}",
    f"- Programs with different coverage: {len(changed_programs)}",
    f"- Production-only programs: {len(production_only)}",
    f"- Missing production tables: {len(missing_tables)}",
    f"- Pending production migrations: {len(production['migration_plan'])}",
    f"- Production blockers: {len(production['blockers'])}",
    "",
    "## Academic Programs",
    "",
    "| Program | Local subjects | Production subjects | Local assessable | Production assessable | Status |",
    "|---|---:|---:|---:|---:|---|",
]

for row in comparison:
    item = row["metrics"]

    lines.append(
        f"| {row['code']} | "
        f"{item['subjects']['local']} | "
        f"{item['subjects']['production']} | "
        f"{item['assessable']['local']} | "
        f"{item['assessable']['production']} | "
        f"{row['status']} |"
    )

lines.extend([
    "",
    "## Academic Mapping Coverage",
    "",
    "| Program | Local mappings | Production mappings | Local prerequisites | Production prerequisites | Local impacts | Production impacts |",
    "|---|---:|---:|---:|---:|---:|---:|",
])

for row in comparison:
    item = row["metrics"]

    lines.append(
        f"| {row['code']} | "
        f"{item['mappings']['local']} | "
        f"{item['mappings']['production']} | "
        f"{item['prerequisites']['local']} | "
        f"{item['prerequisites']['production']} | "
        f"{item['impacts']['local']} | "
        f"{item['impacts']['production']} |"
    )

lines.extend([
    "",
    "## Pending Production Migrations",
    "",
])

if not production["migration_plan"]:
    lines.append(
        "No pending migrations detected."
    )

for migration in production["migration_plan"]:
    lines.append(
        "- "
        + migration["application"]
        + "."
        + migration["migration"]
        + " ("
        + migration["direction"]
        + ")"
    )

lines.extend([
    "",
    "## Production Blockers",
    "",
])

if not production["blockers"]:
    lines.append(
        "No blockers detected by this limited audit."
    )

for blocker in production["blockers"]:
    lines.append("- " + blocker)

lines.extend([
    "",
    "## Security Review Items",
    "",
])

for item in production["security_review"]:
    lines.append("- " + item)

lines.extend([
    "",
    "## Required Safeguards",
    "",
    "- Preserve existing production records.",
    "- Do not copy local primary keys into production.",
    "- Match academic reference data by stable natural keys.",
    "- Review conflicting curriculum definitions.",
    "- Never synchronize private student records.",
    "- Verify the production database backup.",
    "- Review academic mappings before application.",
    "- Review API grants and RLS before exposing new tables.",
    "- Equal counts do not establish identical academic content.",
    "",
    "No production synchronization was performed.",
])

markdown = output.with_suffix(".md")

markdown.write_text(
    "\n".join(lines) + "\n",
    encoding="utf-8",
)

print("=" * 65)
print("LOCAL AND PRODUCTION COMPARISON")
print("=" * 65)

print(
    "Local academic programs:",
    len(local_programs),
)

print(
    "Production academic programs:",
    len(production_programs),
)

print(
    "Missing production programs:",
    ", ".join(missing_programs) or "None",
)

print(
    "Programs with different coverage:",
    ", ".join(changed_programs) or "None",
)

print(
    "Production-only programs:",
    ", ".join(production_only) or "None",
)

print(
    "Missing production tables:",
    len(missing_tables),
)

print(
    "Pending production migrations:",
    len(production["migration_plan"]),
)

print(
    "Production blockers:",
    len(production["blockers"]),
)

print()
print("Database records modified: 0")
print("JSON report:", output)
print("Markdown report:", markdown)
