import csv
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction, connection

from assessments.models import (
    AcademicProgram,
    SubjectPrerequisite,
    SubjectCompetency,
    CompetencyImpact,
)


# Developer-defined advisory relevance profiles.
# 1 = Supporting, 2 = Important, 3 = Direct.
# Each digit corresponds to a competency in code order.
# Existing relevance values are never overwritten.

PROFILES = {
    ("CS132", "IT227"): "23233",

    ("CSIT111", "CS132"): "33321",
    ("CSIT111", "CSIT213"): "11233",

    ("CSIT112", "CSIT212"): "23332",

    ("CSIT121", "CSIT122"): "33333",
    ("CSIT121", "CSIT201"): "33323",

    ("CSIT122", "CSIT221"): "33213",
    ("CSIT122", "CSIT227"): "32323",

    ("CSIT212", "IT365"): "33323",

    ("CSIT213", "IT317"): "32323",

    ("CSIT221", "CSIT226"): "21333",

    ("CSIT226", "CS348"): "21111121",
    ("CSIT226", "CSIT332"): "22121123",
    ("CSIT226", "CSIT335"): "23323333",
    ("CSIT226", "CSIT337"): "33333333",
    ("CSIT226", "CSIT340"): "22223232",
    ("CSIT226", "IT465"): "21323332",

    ("CSIT227", "CSIT228"): "33333",
    ("CSIT227", "CSIT284"): "33223",

    ("CSIT228", "CS348"): "22312",
    ("CSIT228", "CSIT321"): "33333",
    ("CSIT228", "CSIT340"): "33233",
    ("CSIT228", "CSITELEC1"): "33223",
    ("CSIT228", "IT465"): "22312",

    ("CSIT238", "CSIT321"): "33333",

    ("CSIT321", "CS322"): "22221",
    ("CSIT321", "CS345"): "21322",
    ("CSIT321", "CS366"): "21221",
    ("CSIT321", "CSIT341"): "33233",
    ("CSIT321", "CSIT342"): "32333",
    ("CSIT321", "CSIT343"): "32333",
    ("CSIT321", "CSIT348"): "21332",
    ("CSIT321", "CSIT349"): "22332",
    ("CSIT321", "CSIT360"): "32332",
    ("CSIT321", "CSIT440"): "22222",
    ("CSIT321", "CSITELEC2"): "32232",
    ("CSIT321", "CSITELEC3"): "33232",
    ("CSIT321", "CSITELEC4"): "32332",
    ("CSIT321", "IT332"): "33332",
    ("CSIT321", "IT342"): "32333",
    ("CSIT321", "IT461"): "33333",
    ("CSIT321", "IT462"): "33332",
    ("CSIT321", "IT463"): "33222",

    ("CSIT327", "IT334"): "22223",

    ("CSIT385", "IT386"): "33333",

    ("IT227", "IT228"): "33333",

    ("IT228", "CSIT385"): "23333",
    ("IT228", "IT344"): "32333",

    ("IT317", "IT332"): "33333",

    ("IT332", "IT411"): "33333",
    ("IT332", "IT412"): "21232",

    ("IT365", "IT332"): "33332",

    ("NSTP111", "NSTP112"): "33333",

    ("PE103", "PE104"): "33323",
    ("PE103", "PE205"): "32332",
    ("PE103", "PE206"): "32332",
}


class Command(BaseCommand):

    help = (
        "Configure advisory BSIT competency impacts "
        "without modifying existing relevance values."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--apply",
            action="store_true",
            help="Apply validated mappings to the local database.",
        )

    @transaction.atomic
    def handle(self, *args, **options):

        apply = options["apply"]

        host = str(
            connection.settings_dict.get("HOST") or ""
        )

        database = str(
            connection.settings_dict.get("NAME") or ""
        )

        self.stdout.write(f"Database host: {host}")
        self.stdout.write(f"Database name: {database}")

        if apply and (
            host not in ("localhost", "127.0.0.1", "::1")
            or database != "pathimpact_local"
        ):
            raise CommandError(
                "Apply blocked. Only the verified local "
                "pathimpact_local database is permitted."
            )

        program = AcademicProgram.objects.filter(
            code="BSIT"
        ).first()

        if program is None:
            raise CommandError("BSIT program not found.")

        relationships = list(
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

        existing = 0
        planned = []
        review_rows = []
        errors = []
        used_profiles = set()
        candidate_count = 0

        for relationship in relationships:

            source = relationship.prerequisite
            target = relationship.successor

            key = (source.code, target.code)

            mappings = list(
                SubjectCompetency.objects.filter(
                    subject=source
                )
                .select_related("competency")
                .order_by("competency__code")
            )

            if not mappings:
                errors.append(
                    f"{source.code}: no competencies"
                )
                continue

            profile = PROFILES.get(key)

            if profile is not None:
                used_profiles.add(key)

                if len(profile) != len(mappings):
                    errors.append(
                        f"{key}: expected {len(mappings)} "
                        f"weights, received {len(profile)}"
                    )
                    continue

                if any(
                    digit not in "123"
                    for digit in profile
                ):
                    errors.append(
                        f"{key}: invalid relevance value"
                    )
                    continue

            for index, mapping in enumerate(mappings):

                candidate_count += 1

                impact = (
                    CompetencyImpact.objects.filter(
                        prerequisite=relationship,
                        subject_competency=mapping,
                    ).first()
                )

                if impact is not None:

                    existing += 1
                    relevance = impact.relevance
                    status = "EXISTING_PRESERVED"

                elif profile is None:

                    errors.append(
                        f"Missing profile: {source.code} "
                        f"-> {target.code} / "
                        f"{mapping.competency.code}"
                    )
                    continue

                else:

                    relevance = int(profile[index])

                    planned.append(
                        (
                            relationship,
                            mapping,
                            relevance,
                        )
                    )

                    status = "ADVISORY_PROPOSED"

                review_rows.append({
                    "source_code": source.code,
                    "target_code": target.code,
                    "competency_code": mapping.competency.code,
                    "competency_name": mapping.competency.name,
                    "relevance": relevance,
                    "status": status,
                })

        unused = set(PROFILES) - used_profiles

        if unused:
            errors.extend(
                f"Unexpected profile: {key}"
                for key in sorted(unused)
            )

        if len(relationships) != 62:
            errors.append(
                f"Expected 62 relationships, "
                f"found {len(relationships)}"
            )

        if candidate_count != 346:
            errors.append(
                f"Expected 346 candidate mappings, "
                f"found {candidate_count}"
            )

        if errors:
            for error in errors:
                self.stderr.write(error)

            raise CommandError(
                "Validation failed. No changes applied."
            )

        output = (
            Path.cwd()
            / "assessments"
            / "data"
            / "bsit_expanded_impacts.psv"
        )

        output.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with output.open(
            "w",
            encoding="utf-8",
            newline="",
        ) as stream:

            writer = csv.DictWriter(
                stream,
                fieldnames=[
                    "source_code",
                    "target_code",
                    "competency_code",
                    "competency_name",
                    "relevance",
                    "status",
                ],
                delimiter="|",
            )

            writer.writeheader()
            writer.writerows(review_rows)

        self.stdout.write(
            "\nBSIT EXPANDED IMPACT CONFIGURATION"
        )

        self.stdout.write("=" * 60)

        self.stdout.write(
            f"Relationships: {len(relationships)}"
        )

        self.stdout.write(
            f"Candidate mappings: {candidate_count}"
        )

        self.stdout.write(
            f"Existing mappings preserved: {existing}"
        )

        self.stdout.write(
            f"New mappings planned: {len(planned)}"
        )

        if not apply:

            self.stdout.write(
                self.style.SUCCESS(
                    "DRY RUN PASSED. No database changes."
                )
            )

            self.stdout.write(
                f"Review file: {output}"
            )

            return

        created = 0

        for relationship, mapping, relevance in planned:

            impact, was_created = (
                CompetencyImpact.objects.get_or_create(
                    prerequisite=relationship,
                    subject_competency=mapping,
                    defaults={
                        "relevance": relevance,
                    },
                )
            )

            if was_created:
                impact.full_clean()
                created += 1

        final_count = CompetencyImpact.objects.filter(
            prerequisite__in=relationships
        ).count()

        if final_count != candidate_count:
            raise CommandError(
                f"Expected {candidate_count} mappings, "
                f"found {final_count}. Rolling back."
            )

        self.stdout.write(
            f"New mappings created: {created}"
        )

        self.stdout.write(
            f"Final impact mappings: {final_count}"
        )

        self.stdout.write(
            f"Coverage: "
            f"{final_count / candidate_count * 100:.2f}%"
        )

        self.stdout.write(
            self.style.SUCCESS(
                "Expanded BSIT impact configuration complete."
            )
        )
