from django.core.management.base import (
    BaseCommand,
    CommandError,
)
from django.db.models import Count

from assessments.curriculum_structure import (
    get_curriculum_summary,
    load_bsit_curriculum,
)

from assessments.models import (
    AcademicProgram,
    Subject,
    SubjectPrerequisite,
    CompetencyImpact,
)


class Command(BaseCommand):

    help = (
        "Verify expanded BSIT curriculum, "
        "elective grouping and impact coverage."
    )

    def handle(self, *args, **options):

        summary = get_curriculum_summary("BSIT")
        metadata = load_bsit_curriculum()

        program = AcademicProgram.objects.filter(
            code="BSIT"
        ).first()

        if program is None:
            raise CommandError("BSIT program not found.")

        subjects = Subject.objects.filter(
            program=program,
            code__in=metadata.keys(),
        ).annotate(
            competency_count=Count(
                "subjectcompetency",
                distinct=True,
            )
        )

        subject_codes = set(
            subjects.values_list("code", flat=True)
        )

        missing = set(metadata) - subject_codes

        unconfigured = list(
            subjects.filter(
                competency_count=0
            ).values_list("code", flat=True)
        )

        relationships = (
            SubjectPrerequisite.objects.filter(
                prerequisite__program=program,
                successor__program=program,
                prerequisite__code__in=metadata.keys(),
                successor__code__in=metadata.keys(),
            )
        )

        impact_count = CompetencyImpact.objects.filter(
            prerequisite__in=relationships
        ).count()

        self.stdout.write(
            "\nPATHIMPACT CURRICULUM STRUCTURE"
        )

        self.stdout.write("=" * 65)

        for key in (
            "curriculum_year",
            "required_slots",
            "elective_slots",
            "elective_alternatives",
            "catalog_entries",
            "required_units",
        ):
            self.stdout.write(
                f"{key.replace('_', ' ').title()}: "
                f"{summary[key]}"
            )

        self.stdout.write("\nYEAR LEVEL SUMMARY")

        for row in summary["years"]:

            self.stdout.write(
                f"Year {row['year']} | "
                f"Slots: {row['required_slots']} | "
                f"Alternatives: "
                f"{row['elective_alternatives']} | "
                f"Units: {row['units']}"
            )

        self.stdout.write("\nELECTIVE GROUPS")

        for row in metadata.values():

            if row["kind"] != "elective_slot":
                continue

            self.stdout.write(
                f"\n{row['code']} - {row['name']}"
            )

            for alternative in row["alternatives"]:

                self.stdout.write(
                    f"  {alternative['code']} - "
                    f"{alternative['name']}"
                )

        self.stdout.write("\nACADEMIC YEAR REQUIREMENTS")

        for row in metadata.values():

            if (
                row["year_requirement"]
                and row["counts_toward_curriculum"]
            ):
                self.stdout.write(
                    f"{row['code']} | "
                    f"{row['year_requirement']}"
                )

        self.stdout.write("\nDATABASE COVERAGE")

        self.stdout.write(
            f"Catalog subjects: {subjects.count()}/78"
        )

        self.stdout.write(
            f"Assessable subjects: "
            f"{subjects.count() - len(unconfigured)}/78"
        )

        self.stdout.write(
            f"Prerequisite relationships: "
            f"{relationships.count()}"
        )

        self.stdout.write(
            f"Impact mappings: {impact_count}/346"
        )

        errors = []

        if missing:
            errors.append(
                f"Missing subjects: {sorted(missing)}"
            )

        if unconfigured:
            errors.append(
                f"Unconfigured subjects: {unconfigured}"
            )

        if relationships.count() != 62:
            errors.append(
                "Expected 62 prerequisite relationships."
            )

        if impact_count != 346:
            errors.append(
                "Expected 346 impact mappings."
            )

        if errors:

            for error in errors:
                self.stderr.write(error)

            raise CommandError(
                "Curriculum verification incomplete."
            )

        self.stdout.write(
            self.style.SUCCESS(
                "\nCURRICULUM VERIFICATION PASSED"
            )
        )

        self.stdout.write(
            "No database records were modified."
        )
