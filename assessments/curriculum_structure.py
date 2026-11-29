import csv
from collections import defaultdict
from functools import lru_cache
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parent / "data"

CURRICULUM_FILE = (
    DATA_DIR / "bsit_2023_2024_curriculum.psv"
)

ELECTIVES_FILE = (
    DATA_DIR / "bsit_2023_2024_electives.psv"
)


def read_records(path):
    with path.open(
        encoding="utf-8-sig",
        newline="",
    ) as stream:
        return list(
            csv.DictReader(stream, delimiter="|")
        )


@lru_cache(maxsize=1)
def load_bsit_curriculum():

    slots = read_records(CURRICULUM_FILE)
    electives = read_records(ELECTIVES_FILE)

    if len(slots) != 54:
        raise ValueError(
            "Expected 54 BSIT curriculum slots."
        )

    if len(electives) != 24:
        raise ValueError(
            "Expected 24 elective alternatives."
        )

    slot_codes = {
        row["code"] for row in slots
    }

    elective_codes = {
        row["code"] for row in electives
    }

    if len(slot_codes) != len(slots):
        raise ValueError("Duplicate curriculum slot.")

    if len(elective_codes) != len(electives):
        raise ValueError("Duplicate elective alternative.")

    if slot_codes & elective_codes:
        raise ValueError(
            "Elective alternatives overlap curriculum slots."
        )

    if sum(int(row["units"]) for row in slots) != 161:
        raise ValueError(
            "Expected 161 required curriculum units."
        )

    groups = defaultdict(list)

    for row in electives:

        group = row["group"]

        if group not in slot_codes:
            raise ValueError(
                f"Unknown elective group: {group}"
            )

        groups[group].append({
            "code": row["code"],
            "name": row["name"],
        })

    curriculum = {}

    for row in slots:

        code = row["code"]

        alternatives = tuple(
            groups.get(code, ())
        )

        curriculum[code] = {
            "code": code,
            "name": row["name"],
            "year": int(row["year"]),
            "semester": int(row["semester"]),
            "units": int(row["units"]),
            "kind": (
                "elective_slot"
                if alternatives
                else "required"
            ),
            "group": code if alternatives else None,
            "alternatives": alternatives,
            "year_requirement": (
                row.get("year_requirement") or ""
            ).strip(),
            "prerequisites": (
                row.get("prerequisites") or ""
            ).strip(),
            "counts_toward_curriculum": True,
        }

    for row in electives:

        parent = curriculum[row["group"]]

        curriculum[row["code"]] = {
            "code": row["code"],
            "name": row["name"],
            "year": parent["year"],
            "semester": parent["semester"],
            "units": parent["units"],
            "kind": "elective_alternative",
            "group": parent["code"],
            "alternatives": (),
            "year_requirement": parent["year_requirement"],
            "prerequisites": parent["prerequisites"],
            "counts_toward_curriculum": False,
        }

    return curriculum


def get_subject_metadata(program_code, subject_code):

    if program_code != "BSIT":
        return None

    return load_bsit_curriculum().get(subject_code)


def get_curriculum_summary(program_code):

    if program_code != "BSIT":
        return None

    records = load_bsit_curriculum()

    required = [
        row
        for row in records.values()
        if row["counts_toward_curriculum"]
    ]

    alternatives = [
        row
        for row in records.values()
        if row["kind"] == "elective_alternative"
    ]

    elective_slots = [
        row
        for row in required
        if row["kind"] == "elective_slot"
    ]

    years = []

    for year in range(1, 5):

        year_slots = [
            row
            for row in required
            if row["year"] == year
        ]

        year_alternatives = [
            row
            for row in alternatives
            if row["year"] == year
        ]

        years.append({
            "year": year,
            "required_slots": len(year_slots),
            "elective_alternatives": len(
                year_alternatives
            ),
            "units": sum(
                row["units"] for row in year_slots
            ),
        })

    return {
        "program": "BSIT",
        "curriculum_year": "2023-2024",
        "required_slots": len(required),
        "elective_slots": len(elective_slots),
        "elective_alternatives": len(alternatives),
        "catalog_entries": len(records),
        "required_units": sum(
            row["units"] for row in required
        ),
        "years": years,
    }
