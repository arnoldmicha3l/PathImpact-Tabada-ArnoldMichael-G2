from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from assessments.models import (
    AcademicProgram,
    Subject,
    Competency,
    SubjectCompetency,
    SubjectPrerequisite,
    CompetencyImpact,
)


DATA_FILE = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "sample_program_curricula.txt"
)


EXPECTED_PROGRAMS = {
    "BSCS",
    "BSIS",
    "BSCE",
    "BSCpE",
    "BSEE",
    "BSME",
    "BSBA",
    "BSA",
    "BSEd",
}


def load_catalog():
    programs = {}
    current = None

    for number, raw in enumerate(
        DATA_FILE.read_text(encoding="utf-8-sig").splitlines(),
        start=1,
    ):
        line = raw.strip()

        if not line:
            continue

        if line.startswith("[") and line.endswith("]"):
            code, name = line[1:-1].split("|", 1)

            if code in programs:
                raise CommandError(
                    f"Duplicate program: {code}"
                )

            current = {
                "code": code,
                "name": name,
                "subjects": [],
            }

            programs[code] = current
            continue

        if current is None:
            raise CommandError(
                f"Missing program heading at line {number}"
            )

        parts = line.split("|")

        if len(parts) not in (3, 4):
            raise CommandError(
                f"Invalid curriculum row at line {number}"
            )

        code, name, topic_text = parts[:3]

        topics = [
            item.strip()
            for item in topic_text.split(";")
            if item.strip()
        ]

        prerequisites = (
            [
                item.strip()
                for item in parts[3].split(",")
                if item.strip()
            ]
            if len(parts) == 4
            else []
        )

        index = len(current["subjects"])

        current["subjects"].append({
            "code": code,
            "name": name,
            "year": index // 8 + 1,
            "semester": (index % 8) // 4 + 1,
            "units": 3,
            "topics": topics,
            "prerequisites": prerequisites,
        })

    if set(programs) != EXPECTED_PROGRAMS:
        raise CommandError(
            "Unexpected academic program collection."
        )

    for program in programs.values():
        subjects = program["subjects"]

        if len(subjects) != 32:
            raise CommandError(
                f'{program["code"]}: expected 32 subjects.'
            )

        codes = {row["code"] for row in subjects}

        if len(codes) != len(subjects):
            raise CommandError(
                f'{program["code"]}: duplicate subject codes.'
            )

        previous = set()

        for row in subjects:
            if len(row["topics"]) != 3:
                raise CommandError(
                    f'{row["code"]}: expected three competencies.'
                )

            if len(set(row["topics"])) != 3:
                raise CommandError(
                    f'{row["code"]}: duplicate competencies.'
                )

            if not set(row["prerequisites"]).issubset(previous):
                raise CommandError(
                    f'{row["code"]}: invalid prerequisite order.'
                )

            previous.add(row["code"])

    return programs


def ensure_local_database():
    connection.ensure_connection()

    settings = connection.settings_dict

    host = str(settings.get("HOST", ""))
    name = str(settings.get("NAME", ""))

    if (
        host not in {"localhost", "127.0.0.1", "::1"}
        or name != "pathimpact_local"
    ):
        raise CommandError(
            "Import blocked. Use config.local_settings "
            "with the local pathimpact_local database."
        )


def validated_get_or_create(model, lookup, defaults=None):
    defaults = defaults or {}

    existing = model.objects.filter(**lookup).first()

    if existing is not None:
        for field, expected in defaults.items():
            actual = getattr(existing, field)

            if actual != expected:
                raise CommandError(
                    f"Existing {model.__name__} conflict: "
                    f"{lookup}, field={field}"
                )

        return existing, False

    instance = model(**lookup, **defaults)
    instance.full_clean()
    instance.save()

    return instance, True


class Command(BaseCommand):
    help = (
        "Import nine developer-defined sample academic programs. "
        "Existing academic records are preserved."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--apply",
            action="store_true",
            help="Save the validated catalog locally.",
        )

    def handle(self, *args, **options):
        ensure_local_database()

        programs = load_catalog()

        expected_subjects = sum(
            len(program["subjects"])
            for program in programs.values()
        )

        expected_competencies = sum(
            len(subject["topics"])
            for program in programs.values()
            for subject in program["subjects"]
        )

        expected_links = sum(
            len(subject["prerequisites"])
            for program in programs.values()
            for subject in program["subjects"]
        )

        self.stdout.write(
            "\nPATHIMPACT MULTI-PROGRAM CATALOG"
        )

        self.stdout.write(
            "Source: Developer-defined sample curricula"
        )

        self.stdout.write(
            f"Additional programs: {len(programs)}"
        )

        self.stdout.write(
            f"Subjects: {expected_subjects}"
        )

        self.stdout.write(
            f"Competencies: {expected_competencies}"
        )

        self.stdout.write(
            f"Prerequisite relationships: {expected_links}"
        )

        self.stdout.write(
            f"Advisory impacts: {expected_links * 3}"
        )

        for program in programs.values():
            self.stdout.write(
                f'{program["code"]}: '
                f'{len(program["subjects"])} subjects'
            )

        if not options["apply"]:
            self.stdout.write(
                self.style.SUCCESS(
                    "\nReference validation passed. "
                    "No database records changed."
                )
            )
            return

        created = {
            "programs": 0,
            "subjects": 0,
            "competencies": 0,
            "mappings": 0,
            "prerequisites": 0,
            "impacts": 0,
        }

        with transaction.atomic():
            list(
                AcademicProgram.objects
                .select_for_update()
                .order_by("pk")
            )

            for program_data in programs.values():
                program, is_new = validated_get_or_create(
                    AcademicProgram,
                    {"code": program_data["code"]},
                    {"name": program_data["name"]},
                )

                created["programs"] += int(is_new)

                subjects = {}
                mappings = {}

                for row in program_data["subjects"]:
                    subject, is_new = validated_get_or_create(
                        Subject,
                        {
                            "program": program,
                            "code": row["code"],
                        },
                        {
                            "name": row["name"],
                            "year_level": row["year"],
                            "semester": row["semester"],
                            "units": row["units"],
                        },
                    )

                    created["subjects"] += int(is_new)

                    subjects[row["code"]] = subject
                    mappings[row["code"]] = []

                    for index, topic in enumerate(
                        row["topics"],
                        start=1,
                    ):
                        competency_code = (
                            f'{program.code.upper()}-'
                            f'{row["code"]}-{index:02d}'
                        )

                        description = (
                            f"Assess your ability to explain, "
                            f"apply and demonstrate {topic.lower()} "
                            f'in the context of {row["name"]}.'
                        )

                        competency, is_new = (
                            validated_get_or_create(
                                Competency,
                                {"code": competency_code},
                                {
                                    "name": topic,
                                    "description": description,
                                },
                            )
                        )

                        created["competencies"] += int(is_new)

                        mapping, is_new = (
                            validated_get_or_create(
                                SubjectCompetency,
                                {
                                    "subject": subject,
                                    "competency": competency,
                                },
                            )
                        )

                        created["mappings"] += int(is_new)

                        mappings[row["code"]].append(mapping)

                for row in program_data["subjects"]:
                    successor = subjects[row["code"]]

                    for source_code in row["prerequisites"]:
                        prerequisite = subjects[source_code]

                        relationship, is_new = (
                            validated_get_or_create(
                                SubjectPrerequisite,
                                {
                                    "prerequisite": prerequisite,
                                    "successor": successor,
                                },
                            )
                        )

                        created["prerequisites"] += int(is_new)

                        for mapping in mappings[source_code]:
                            impact, is_new = (
                                validated_get_or_create(
                                    CompetencyImpact,
                                    {
                                        "prerequisite": relationship,
                                        "subject_competency": mapping,
                                    },
                                    {"relevance": 2},
                                )
                            )

                            created["impacts"] += int(is_new)

                self.stdout.write(
                    self.style.SUCCESS(
                        f"{program.code}: imported successfully."
                    )
                )

        self.stdout.write("\nCREATED RECORDS")

        for key, value in created.items():
            self.stdout.write(
                f"{key.title()}: {value}"
            )

        self.stdout.write(
            self.style.SUCCESS(
                "\nMulti-program import completed."
            )
        )

        self.stdout.write(
            "Existing BSIT records were not modified."
        )

        self.stdout.write(
            "Generated competencies and relevance values "
            "are advisory reference data."
        )
