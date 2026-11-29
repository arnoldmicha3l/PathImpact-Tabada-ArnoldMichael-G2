from django.core.management.base import (
    BaseCommand,
    CommandError,
)

from accounts.academic_management import (
    build_academic_management,
)


class Command(BaseCommand):

    help = (
        "Inspect academic catalog coverage "
        "without modifying database records."
    )

    def add_arguments(self, parser):

        parser.add_argument(
            "--program",
            type=str,
            default="",
            help="Filter by academic program code.",
        )

        parser.add_argument(
            "--strict",
            action="store_true",
            help=(
                "Return a nonzero exit code "
                "when configuration issues exist."
            ),
        )

    def handle(self, *args, **options):

        catalog = build_academic_management()

        rows = catalog["programs"]

        program_code = options[
            "program"
        ].strip().casefold()

        if program_code:

            rows = [
                row
                for row in rows
                if (
                    row["program"].code.casefold()
                    == program_code
                )
            ]

            if not rows:

                raise CommandError(
                    "Academic program not found."
                )

        selected_ids = {
            row["program"].pk
            for row in rows
        }

        issues = [
            issue
            for issue in catalog["issues"]
            if issue["program_id"] in selected_ids
        ]

        self.stdout.write(
            self.style.SUCCESS(
                "\nPATHIMPACT ACADEMIC CATALOG AUDIT"
            )
        )

        self.stdout.write(
            "=" * 64
        )

        for row in rows:

            self.stdout.write(
                "\n"
                + row["program"].code
                + " - "
                + row["program"].name
            )

            self.stdout.write(
                f"  Catalog subjects: {row['subject_count']}"
            )

            self.stdout.write(
                f"  Mapped subjects: {row['mapped_count']}"
            )

            self.stdout.write(
                f"  Unmapped subjects: {row['unmapped_count']}"
            )

            self.stdout.write(
                f"  Competency mappings: {row['mapping_count']}"
            )

            self.stdout.write(
                f"  Mapping coverage: {row['mapping_coverage']}%"
            )

            self.stdout.write(
                f"  Prerequisites: {row['relationship_count']}"
            )

            self.stdout.write(
                "  Configured relationships: "
                f"{row['configured_relationship_count']}"
            )

            self.stdout.write(
                f"  Valid impacts: {row['valid_impact_count']}"
            )

            self.stdout.write(
                f"  Possible impact coverage: "
                f"{row['impact_coverage']}%"
            )

            self.stdout.write(
                f"  Configuration issues: {row['issue_count']}"
            )

            self.stdout.write(
                f"  Status: {row['status'].upper()}"
            )

            for year in row["years"]:

                self.stdout.write(
                    f"    Year {year['year']}: "
                    f"{year['mapped_count']}/"
                    f"{year['subject_count']} mapped"
                )

        self.stdout.write(
            "\nCONFIGURATION REVIEW QUEUE"
        )

        self.stdout.write(
            "-" * 64
        )

        for issue in issues:

            message = (
                f"[{issue['severity'].upper()}] "
                f"{issue['code']} - "
                f"{issue['title']}: "
                f"{issue['description']}"
            )

            if issue["severity"] == "error":

                self.stdout.write(
                    self.style.ERROR(message)
                )

            else:

                self.stdout.write(
                    self.style.WARNING(message)
                )

        self.stdout.write(
            "\nSUMMARY"
        )

        self.stdout.write(
            f"Programs inspected: {len(rows)}"
        )

        self.stdout.write(
            f"Configuration issues: {len(issues)}"
        )

        self.stdout.write(
            "Database changes: NONE"
        )

        if options["strict"] and issues:

            raise CommandError(
                "Configuration review is required."
            )

        self.stdout.write(
            self.style.SUCCESS(
                "ACADEMIC CATALOG AUDIT COMPLETE"
            )
        )
