from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count

from assessments.models import (
    AcademicProgram,
    Subject,
    SubjectCompetency,
    SubjectPrerequisite,
    CompetencyImpact,
)


class Command(BaseCommand):
    help = "Verify multi-program academic catalog coverage."

    def add_arguments(self, parser):
        parser.add_argument(
            "--strict",
            action="store_true",
        )

    def handle(self, *args, **options):
        total_subjects = 0
        total_assessable = 0
        total_relationships = 0
        total_impacts = 0
        problems = []

        programs = AcademicProgram.objects.order_by("code")

        self.stdout.write(
            "\nPATHIMPACT ACADEMIC COVERAGE REPORT"
        )

        for program in programs:
            subjects = (
                Subject.objects
                .filter(program=program)
                .exclude(code="DB-FND")
                .annotate(
                    mapping_count=Count(
                        "subjectcompetency",
                        distinct=True,
                    )
                )
            )

            subject_count = subjects.count()

            assessable_count = subjects.filter(
                mapping_count__gt=0
            ).count()

            relationships = (
                SubjectPrerequisite.objects
                .filter(
                    prerequisite__program=program,
                    successor__program=program,
                )
                .exclude(prerequisite__code="DB-FND")
                .exclude(successor__code="DB-FND")
            )

            impacts = CompetencyImpact.objects.filter(
                prerequisite__in=relationships
            )

            self.stdout.write(
                f"\n{program.code} - {program.name}"
            )

            self.stdout.write(
                f"Subjects: {subject_count}"
            )

            self.stdout.write(
                f"Assessable: {assessable_count}"
            )

            self.stdout.write(
                f"Prerequisites: {relationships.count()}"
            )

            self.stdout.write(
                f"Impacts: {impacts.count()}"
            )

            for year in range(1, 5):
                year_subjects = subjects.filter(
                    year_level=year
                )

                self.stdout.write(
                    f"Year {year}: "
                    f"{year_subjects.count()} subjects | "
                    f"{year_subjects.filter(mapping_count__gt=0).count()} "
                    f"assessable"
                )

            for subject in subjects.filter(mapping_count=0):
                problems.append(
                    f"{program.code}: "
                    f"{subject.code} has no competencies."
                )

            for relationship in relationships.select_related(
                "prerequisite",
                "successor",
            ):
                expected = set(
                    SubjectCompetency.objects.filter(
                        subject=relationship.prerequisite
                    ).values_list("pk", flat=True)
                )

                actual = set(
                    CompetencyImpact.objects.filter(
                        prerequisite=relationship
                    ).values_list(
                        "subject_competency_id",
                        flat=True,
                    )
                )

                if expected != actual:
                    problems.append(
                        f"{program.code}: "
                        f"{relationship.prerequisite.code} -> "
                        f"{relationship.successor.code} "
                        f"has incomplete or invalid impact coverage."
                    )

            total_subjects += subject_count
            total_assessable += assessable_count
            total_relationships += relationships.count()
            total_impacts += impacts.count()

        for relationship in (
            SubjectPrerequisite.objects.select_related(
                "prerequisite",
                "successor",
            )
        ):
            if (
                relationship.prerequisite.program_id
                != relationship.successor.program_id
            ):
                problems.append(
                    f"Cross-program prerequisite: "
                    f"{relationship.pk}"
                )

        for impact in (
            CompetencyImpact.objects.select_related(
                "prerequisite",
                "subject_competency",
            )
        ):
            if (
                impact.subject_competency.subject_id
                != impact.prerequisite.prerequisite_id
            ):
                problems.append(
                    f"Invalid competency impact: {impact.pk}"
                )

        self.stdout.write("\nOVERALL COVERAGE")

        self.stdout.write(
            f"Programs: {programs.count()}"
        )

        self.stdout.write(
            f"Subjects: {total_subjects}"
        )

        self.stdout.write(
            f"Assessable subjects: {total_assessable}"
        )

        self.stdout.write(
            f"Prerequisites: {total_relationships}"
        )

        self.stdout.write(
            f"Impacts: {total_impacts}"
        )

        self.stdout.write(
            f"Configuration issues: {len(problems)}"
        )

        if problems:
            for problem in problems:
                self.stdout.write(
                    self.style.WARNING(problem)
                )

            if options["strict"]:
                raise CommandError(
                    "Academic coverage verification failed."
                )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    "ACADEMIC COVERAGE VERIFIED"
                )
            )
