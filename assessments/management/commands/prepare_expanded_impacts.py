import csv
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from assessments.models import (
    AcademicProgram,
    SubjectPrerequisite,
    SubjectCompetency,
    CompetencyImpact,
)


class Command(BaseCommand):

    help = "Prepare a reviewable BSIT competency impact matrix."

    def handle(self, *args, **options):

        program = AcademicProgram.objects.filter(
            code="BSIT"
        ).first()

        if program is None:
            raise CommandError("BSIT program does not exist.")

        relationships = (
            SubjectPrerequisite.objects.filter(
                prerequisite__program=program,
                successor__program=program,
            )
            .exclude(prerequisite__code="DB-FND")
            .exclude(successor__code="DB-FND")
            .select_related("prerequisite", "successor")
            .order_by(
                "prerequisite__code",
                "successor__code",
            )
        )

        mappings = {}

        for mapping in (
            SubjectCompetency.objects.filter(
                subject__program=program
            )
            .select_related("subject", "competency")
            .order_by("competency__code")
        ):
            mappings.setdefault(
                mapping.subject_id, []
            ).append(mapping)

        existing = {
            (
                impact.prerequisite_id,
                impact.subject_competency_id,
            ): impact.relevance
            for impact in CompetencyImpact.objects.filter(
                prerequisite__in=relationships
            )
        }

        rows = []
        missing = 0
        preserved = 0

        for relationship in relationships:

            for mapping in mappings.get(
                relationship.prerequisite_id, []
            ):

                key = (
                    relationship.pk,
                    mapping.pk,
                )

                relevance = existing.get(key)

                if relevance is None:
                    missing += 1
                    status = "REVIEW_REQUIRED"
                else:
                    preserved += 1
                    status = "EXISTING"

                rows.append({
                    "source_code": relationship.prerequisite.code,
                    "source_name": relationship.prerequisite.name,
                    "target_code": relationship.successor.code,
                    "target_name": relationship.successor.name,
                    "competency_code": mapping.competency.code,
                    "competency_name": mapping.competency.name,
                    "relevance": relevance if relevance is not None else "",
                    "status": status,
                })

        output = (
            Path.cwd()
            / "assessments/data/bsit_impact_review.psv"
        )

        output.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        fields = [
            "source_code",
            "source_name",
            "target_code",
            "target_name",
            "competency_code",
            "competency_name",
            "relevance",
            "status",
        ]

        with output.open(
            "w",
            encoding="utf-8",
            newline="",
        ) as stream:

            writer = csv.DictWriter(
                stream,
                fieldnames=fields,
                delimiter="|",
            )

            writer.writeheader()
            writer.writerows(rows)

        self.stdout.write("\nCOMPETENCY IMPACT COVERAGE")
        self.stdout.write("=" * 60)
        self.stdout.write(
            f"Prerequisite relationships: {relationships.count()}"
        )
        self.stdout.write(
            f"Candidate impact mappings: {len(rows)}"
        )
        self.stdout.write(
            f"Existing mappings preserved: {preserved}"
        )
        self.stdout.write(
            f"Mappings requiring review: {missing}"
        )
        self.stdout.write(f"Output: {output}")
        self.stdout.write(
            self.style.SUCCESS(
                "Review matrix generated. No database records modified."
            )
        )
