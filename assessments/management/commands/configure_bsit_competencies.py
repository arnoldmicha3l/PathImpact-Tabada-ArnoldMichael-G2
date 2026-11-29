import csv
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from assessments.models import (
    AcademicProgram,
    Subject,
    Competency,
    SubjectCompetency,
)

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


class Command(BaseCommand):

    help = "Configure generated BSIT self-assessment competencies."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):

        with (
            DATA_DIR / "bsit_competency_topics.psv"
        ).open(encoding="utf-8-sig", newline="") as stream:

            rows = list(
                csv.DictReader(stream, delimiter="|")
            )

        program = AcademicProgram.objects.filter(
            code="BSIT"
        ).first()

        if program is None:
            raise CommandError("Import the BSIT curriculum first.")

        configured = 0
        pending = []
        missing = []

        for row in rows:

            subject = Subject.objects.filter(
                program=program,
                code=row["code"],
            ).first()

            if subject is None:
                missing.append(row["code"])
                continue

            if SubjectCompetency.objects.filter(
                subject=subject
            ).exists():

                configured += 1
                continue

            topics = [
                value.strip()
                for value in row["topics"].split(";")
                if value.strip()
            ]

            if not topics:
                raise CommandError(
                    f"No competencies: {subject.code}"
                )

            pending.append((subject, topics))

        self.stdout.write(
            f"Previously configured subjects: {configured}"
        )

        self.stdout.write(
            f"Subjects awaiting configuration: {len(pending)}"
        )

        self.stdout.write(
            f"New competency mappings: "
            f"{sum(len(topics) for _, topics in pending)}"
        )

        self.stdout.write(
            f"Elective alternatives not yet imported: {len(missing)}"
        )

        if not options["apply"]:
            self.stdout.write(
                "PREVIEW ONLY. No database changes."
            )
            return

        created_count = 0

        with transaction.atomic():

            AcademicProgram.objects.select_for_update().get(
                pk=program.pk
            )

            for subject, topics in pending:

                if SubjectCompetency.objects.filter(
                    subject=subject
                ).exists():
                    continue

                for index, topic in enumerate(topics, 1):

                    code = f"BSIT-{subject.code}-{index:02d}"

                    competency, created = (
                        Competency.objects.get_or_create(
                            code=code,
                            defaults={
                                "name": topic,
                                "description": (
                                    "Generated demonstration competency. "
                                    f"Evaluate your ability to explain "
                                    f"and apply {topic.lower()} "
                                    f"in the context of {subject.name}."
                                ),
                            },
                        )
                    )

                    if not created and competency.name != topic:
                        raise CommandError(
                            f"Competency code collision: {code}"
                        )

                    _, mapping_created = (
                        SubjectCompetency.objects.get_or_create(
                            subject=subject,
                            competency=competency,
                        )
                    )

                    created_count += int(mapping_created)

        self.stdout.write(
            self.style.SUCCESS(
                f"Created {created_count} competency mappings."
            )
        )

        self.stdout.write(
            "Existing competency mappings were preserved."
        )
