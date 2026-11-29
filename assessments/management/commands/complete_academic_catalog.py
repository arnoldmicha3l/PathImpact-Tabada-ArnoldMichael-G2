import csv
from collections import Counter
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from assessments.models import (
    AcademicProgram,
    Subject,
    SubjectPrerequisite,
    Competency,
    SubjectCompetency,
)

DATA = Path(__file__).resolve().parents[2] / "data"

ALIASES = {
    "GE-IT1": ("GE IT1", "GEIT1"),
    "GE-CCS2": ("GE CCS2", "GECCS2"),
    "GE-CCS3": ("GE CCS3", "GECCS3"),
    "IT-FREEEL2": ("ITFREEEL2", "IT FREEEL2"),
}


def read_rows(filename):
    with (DATA / filename).open(
        encoding="utf-8-sig",
        newline="",
    ) as stream:
        return list(csv.DictReader(stream, delimiter="|"))


def save_validated(model, **values):
    instance = model(**values)
    instance.full_clean()
    instance.save()
    return instance


class Command(BaseCommand):

    help = "Complete the BSIT academic demonstration catalog."

    def add_arguments(self, parser):
        parser.add_argument(
            "--apply",
            action="store_true",
        )

    def handle(self, *args, **options):

        curriculum = read_rows(
            "bsit_2023_2024_curriculum.psv"
        )

        electives = read_rows(
            "bsit_2023_2024_electives.psv"
        )

        competency_rows = read_rows(
            "bsit_competency_topics.psv"
        )

        slots = {
            row["code"]: row
            for row in curriculum
        }

        topics = {
            row["code"]: [
                topic.strip()
                for topic in row["topics"].split(";")
                if topic.strip()
            ]
            for row in competency_rows
        }

        if len(curriculum) != 54 or len(slots) != 54:
            raise CommandError("Expected 54 curriculum slots.")

        if len(electives) != 24:
            raise CommandError("Expected 24 elective alternatives.")

        if sum(int(row["units"]) for row in curriculum) != 161:
            raise CommandError("Invalid curriculum unit total.")

        years = Counter(
            int(row["year"])
            for row in curriculum
        )

        if years != {1: 17, 2: 16, 3: 14, 4: 7}:
            raise CommandError("Invalid year distribution.")

        catalog = dict(slots)

        for row in electives:

            if row["group"] not in slots:
                raise CommandError(
                    f"Invalid elective group: {row['group']}"
                )

            if row["code"] in catalog:
                raise CommandError(
                    f"Duplicate elective: {row['code']}"
                )

            parent = slots[row["group"]]

            catalog[row["code"]] = {
                **parent,
                "code": row["code"],
                "name": row["name"],
                "elective_group": row["group"],
            }

        for code, row in catalog.items():

            if code not in topics or not topics[code]:
                raise CommandError(
                    f"Missing competency definitions: {code}"
                )

            for prerequisite in filter(
                None,
                row["prerequisites"].split(","),
            ):
                if prerequisite not in catalog:
                    raise CommandError(
                        f"Unknown prerequisite: {prerequisite}"
                    )

        self.stdout.write("\nPATHIMPACT ACADEMIC CATALOG")
        self.stdout.write("=" * 65)
        self.stdout.write("Required curriculum slots: 54")
        self.stdout.write("Elective alternatives: 24")
        self.stdout.write("Total catalog entries: 78")
        self.stdout.write("Required curriculum units: 161")
        self.stdout.write("Academic years: 1-4")

        with transaction.atomic():

            list(
                AcademicProgram.objects
                .select_for_update()
                .order_by("pk")
                .values_list("pk", flat=True)
            )

            program = AcademicProgram.objects.filter(
                code="BSIT"
            ).first()

            if program is None:
                program = save_validated(
                    AcademicProgram,
                    code="BSIT",
                    name=(
                        "Bachelor of Science in "
                        "Information Technology"
                    ),
                )

            subjects = {}

            created_subjects = 0
            updated_subjects = 0
            created_mappings = 0
            created_relationships = 0

            for code, row in catalog.items():

                candidates = [
                    code,
                    *ALIASES.get(code, ()),
                ]

                matches = list(
                    Subject.objects.filter(
                        program=program,
                        code__in=candidates,
                    )
                )

                if len(matches) > 1:
                    raise CommandError(
                        f"Conflicting subject aliases: {code}"
                    )

                values = {
                    "code": code,
                    "name": row["name"],
                    "year_level": int(row["year"]),
                    "semester": int(row["semester"]),
                    "units": int(row["units"]),
                }

                if matches:

                    subject = matches[0]

                    changed = [
                        field
                        for field, value in values.items()
                        if getattr(subject, field) != value
                    ]

                    if changed:

                        for field in changed:
                            setattr(
                                subject,
                                field,
                                values[field],
                            )

                        subject.full_clean()
                        subject.save(update_fields=changed)

                        updated_subjects += 1

                else:

                    subject = save_validated(
                        Subject,
                        program=program,
                        **values,
                    )

                    created_subjects += 1

                subjects[code] = subject

                if SubjectCompetency.objects.filter(
                    subject=subject
                ).exists():
                    continue

                for index, topic in enumerate(
                    topics[code],
                    start=1,
                ):

                    competency_code = (
                        f"BSIT-{code}-{index:02d}"
                    )

                    competency = Competency.objects.filter(
                        code=competency_code
                    ).first()

                    if competency is None:

                        competency = save_validated(
                            Competency,
                            code=competency_code,
                            name=topic,
                            description=(
                                "Generated demonstration "
                                "competency. Assess your ability "
                                f"to explain and apply "
                                f"{topic.lower()} in "
                                f"{subject.name}."
                            ),
                        )

                    elif competency.name != topic:

                        raise CommandError(
                            "Competency code collision: "
                            + competency_code
                        )

                    save_validated(
                        SubjectCompetency,
                        subject=subject,
                        competency=competency,
                    )

                    created_mappings += 1

            for code, row in catalog.items():

                for prerequisite in filter(
                    None,
                    row["prerequisites"].split(","),
                ):

                    source = subjects[prerequisite]
                    target = subjects[code]

                    if SubjectPrerequisite.objects.filter(
                        prerequisite=source,
                        successor=target,
                    ).exists():
                        continue

                    save_validated(
                        SubjectPrerequisite,
                        prerequisite=source,
                        successor=target,
                    )

                    created_relationships += 1

            configured = SubjectCompetency.objects.filter(
                subject_id__in=[
                    subject.pk
                    for subject in subjects.values()
                ]
            ).values(
                "subject_id"
            ).distinct().count()

            if configured != 78:
                raise CommandError(
                    f"Incomplete assessment coverage: "
                    f"{configured}/78"
                )

            self.stdout.write("")
            self.stdout.write(
                f"New subjects: {created_subjects}"
            )
            self.stdout.write(
                f"Updated subjects: {updated_subjects}"
            )
            self.stdout.write(
                f"New mappings: {created_mappings}"
            )
            self.stdout.write(
                f"New prerequisites: {created_relationships}"
            )
            self.stdout.write(
                f"Assessable catalog entries: {configured}/78"
            )

            if not options["apply"]:

                transaction.set_rollback(True)

                self.stdout.write(
                    self.style.WARNING(
                        "PREVIEW PASSED. All changes rolled back."
                    )
                )

            else:

                self.stdout.write(
                    self.style.SUCCESS(
                        "ACADEMIC CATALOG IMPORT COMPLETED."
                    )
                )
