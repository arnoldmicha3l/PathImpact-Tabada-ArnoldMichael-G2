import csv
from collections import Counter
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from assessments.models import (
    AcademicProgram,
    Subject,
    SubjectPrerequisite,
)


DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def read_data(filename):
    with (DATA_DIR / filename).open(
        encoding="utf-8-sig",
        newline="",
    ) as stream:
        return list(csv.DictReader(stream, delimiter="|"))


class Command(BaseCommand):

    help = (
        "Import the complete BSIT 2023-2024 curriculum "
        "without deleting existing academic records."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--apply",
            action="store_true",
            help="Persist the validated curriculum.",
        )

    def handle(self, *args, **options):

        subjects = read_data(
            "bsit_2023_2024_curriculum.psv"
        )

        electives = read_data(
            "bsit_2023_2024_electives.psv"
        )

        codes = {row["code"] for row in subjects}

        if len(subjects) != 54 or len(codes) != 54:
            raise CommandError(
                "Expected 54 unique curriculum slots."
            )

        if len(electives) != 24:
            raise CommandError(
                "Expected 24 elective alternatives."
            )

        units = sum(
            int(row["units"]) for row in subjects
        )

        if units != 161:
            raise CommandError(
                f"Invalid curriculum units: {units}"
            )

        counts = Counter(
            int(row["year"]) for row in subjects
        )

        if counts != {1: 17, 2: 16, 3: 14, 4: 7}:
            raise CommandError(
                "Unexpected academic year distribution."
            )

        edges = set()

        for row in subjects:

            for prerequisite in filter(
                None,
                row["prerequisites"].split(","),
            ):

                if prerequisite not in codes:
                    raise CommandError(
                        f"Unknown prerequisite: {prerequisite}"
                    )

                if prerequisite == row["code"]:
                    raise CommandError(
                        "Self-referencing prerequisite."
                    )

                edges.add(
                    (prerequisite, row["code"])
                )

        for row in electives:

            if row["group"] not in codes:
                raise CommandError(
                    f"Unknown elective group: {row['group']}"
                )

        self.stdout.write("")
        self.stdout.write(
            "BSIT CURRICULUM 2023-2024"
        )
        self.stdout.write("=" * 65)

        for year in range(1, 5):

            self.stdout.write("")
            self.stdout.write(f"YEAR {year}")

            for semester in (1, 2):

                self.stdout.write(
                    f"Semester {semester}"
                )

                for row in subjects:

                    if (
                        int(row["year"]) == year
                        and int(row["semester"]) == semester
                    ):

                        self.stdout.write(
                            f"  {row['code']:<12} "
                            f"{row['name']}"
                        )

        self.stdout.write("")
        self.stdout.write(f"Curriculum slots: {len(subjects)}")
        self.stdout.write(f"Elective alternatives: {len(electives)}")
        self.stdout.write(f"Academic units: {units}")
        self.stdout.write(f"Subject prerequisites: {len(edges)}")

        if not options["apply"]:

            self.stdout.write(
                self.style.WARNING(
                    "PREVIEW ONLY. No database records modified."
                )
            )

            return

        with transaction.atomic():

            program, _ = AcademicProgram.objects.get_or_create(
                code="BSIT",
                defaults={
                    "name": "Bachelor of Science in Information Technology",
                },
            )

            program = (
                AcademicProgram.objects
                .select_for_update()
                .get(pk=program.pk)
            )

            mapped = {}
            created_subjects = 0
            updated_subjects = 0

            aliases = {
                "GE-IT1": ["GE IT1", "GEIT1"],
                "GE-CCS2": ["GE CCS2", "GECCS2"],
                "GE-CCS3": ["GE CCS3", "GECCS3"],
                "IT-FREEEL2": ["ITFREEEL2", "IT FREEEL2"],
            }

            for row in subjects:

                candidates = [
                    row["code"],
                    *aliases.get(row["code"], []),
                ]

                existing = list(
                    Subject.objects.filter(
                        program=program,
                        code__in=candidates,
                    )
                )

                if len(existing) > 1:
                    raise CommandError(
                        "Duplicate subject aliases detected: "
                        + row["code"]
                    )

                values = {
                    "name": row["name"],
                    "year_level": int(row["year"]),
                    "semester": int(row["semester"]),
                    "units": int(row["units"]),
                }

                if existing:

                    subject = existing[0]

                    changed = []

                    for field, value in values.items():

                        if getattr(subject, field) != value:
                            setattr(subject, field, value)
                            changed.append(field)

                    if subject.code != row["code"]:
                        subject.code = row["code"]
                        changed.append("code")

                    if changed:
                        subject.full_clean()
                        subject.save(update_fields=changed)
                        updated_subjects += 1

                else:

                    subject = Subject(
                        program=program,
                        code=row["code"],
                        **values,
                    )

                    subject.full_clean()
                    subject.save()

                    created_subjects += 1

                mapped[row["code"]] = subject

            created_edges = 0

            for prerequisite, successor in sorted(edges):

                link, created = (
                    SubjectPrerequisite.objects.get_or_create(
                        prerequisite=mapped[prerequisite],
                        successor=mapped[successor],
                    )
                )

                if created:
                    link.full_clean()
                    created_edges += 1

            self.stdout.write("")
            self.stdout.write(
                self.style.SUCCESS(
                    "CURRICULUM IMPORT COMPLETED"
                )
            )

            self.stdout.write(
                f"New subjects: {created_subjects}"
            )

            self.stdout.write(
                f"Updated subjects: {updated_subjects}"
            )

            self.stdout.write(
                f"New prerequisite relationships: {created_edges}"
            )

            self.stdout.write(
                "Existing assessments and competency mappings preserved."
            )

            self.stdout.write(
                "Elective alternatives and year-level requirements "
                "remain in the curriculum source files."
            )
