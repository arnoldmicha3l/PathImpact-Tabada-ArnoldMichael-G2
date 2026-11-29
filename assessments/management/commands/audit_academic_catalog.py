from django.core.management.base import BaseCommand
from django.db.models import Count

from assessments.models import (
    AcademicProgram,
    Subject,
    SubjectCompetency,
    SubjectPrerequisite,
    CompetencyImpact,
)


class Command(BaseCommand):

    help = (
        "Audit academic catalog completeness "
        "without modifying database records."
    )

    def handle(self, *args, **options):

        self.stdout.write("=" * 80)

        self.stdout.write(
            self.style.SUCCESS(
                "PATHIMPACT ACADEMIC CATALOG AUDIT"
            )
        )

        self.stdout.write("=" * 80)

        total_subjects = 0
        total_configured = 0

        programs = AcademicProgram.objects.order_by(
            "code"
        )

        for program in programs:

            self.stdout.write("")
            self.stdout.write(
                f"{program.code} - {program.name}"
            )

            self.stdout.write("-" * 80)

            subjects = (
                Subject.objects
                .filter(program=program)
                .exclude(code="DB-FND")
                .annotate(
                    competency_count=Count(
                        "subjectcompetency",
                        distinct=True,
                    )
                )
                .order_by(
                    "year_level",
                    "semester",
                    "code",
                )
            )

            configured = 0
            missing = 0

            for subject in subjects:

                total_subjects += 1

                if subject.competency_count:

                    configured += 1
                    total_configured += 1

                    status = self.style.SUCCESS(
                        "CONFIGURED"
                    )

                else:

                    missing += 1

                    status = self.style.WARNING(
                        "MAPPING REQUIRED"
                    )

                self.stdout.write(
                    f"{subject.code:<15} "
                    f"{subject.competency_count:<4} "
                    f"{status} | "
                    f"{subject.name}"
                )

            total = configured + missing

            coverage = (
                configured / total * 100
                if total
                else 0
            )

            self.stdout.write("-" * 80)

            self.stdout.write(
                f"Academic subjects: {total}"
            )

            self.stdout.write(
                f"Configured subjects: {configured}"
            )

            self.stdout.write(
                f"Unconfigured subjects: {missing}"
            )

            self.stdout.write(
                f"Competency coverage: {coverage:.2f}%"
            )

        self.stdout.write("")
        self.stdout.write("=" * 80)
        self.stdout.write("SYSTEM SUMMARY")
        self.stdout.write("=" * 80)

        self.stdout.write(
            f"Academic programs: "
            f"{AcademicProgram.objects.count()}"
        )

        self.stdout.write(
            f"Academic subjects excluding prototype: "
            f"{total_subjects}"
        )

        self.stdout.write(
            f"Configured academic subjects: "
            f"{total_configured}"
        )

        self.stdout.write(
            f"Subject competency mappings: "
            f"{SubjectCompetency.objects.count()}"
        )

        self.stdout.write(
            f"Prerequisite relationships: "
            f"{SubjectPrerequisite.objects.count()}"
        )

        self.stdout.write(
            f"Competency impacts: "
            f"{CompetencyImpact.objects.count()}"
        )

        coverage = (
            total_configured / total_subjects * 100
            if total_subjects
            else 0
        )

        self.stdout.write(
            f"Overall academic coverage: "
            f"{coverage:.2f}%"
        )

        self.stdout.write("")

        if total_subjects == total_configured:

            self.stdout.write(
                self.style.SUCCESS(
                    "All included subjects have competency mappings."
                )
            )

        else:

            self.stdout.write(
                self.style.WARNING(
                    "Academic competency configuration is incomplete."
                )
            )

        self.stdout.write(
            "No database records were modified."
        )
