
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

from assessments.competency_reference import (
    PROGRAM_CODE,
    SOURCE_SUBJECT_CODE,
    REFERENCE_VERSION,
    REFERENCE_DISCLAIMER,
    COMPETENCIES,
    SUCCESSORS,
    RELEVANCE_MATRIX,
    IMPACTS,
)

from assessments.models import (
    AcademicProgram,
    Subject,
    SubjectPrerequisite,
    Competency,
    SubjectCompetency,
    CompetencyImpact,
)


class Command(BaseCommand):

    help = (
        "Validate or load the PathImpact competency "
        "reference catalog without overwriting "
        "existing academic or assessment records."
    )

    def add_arguments(self, parser):

        parser.add_argument(
            "--apply",
            action="store_true",
            help="Persist the validated competency catalog.",
        )

    # =================================================
    # 01 | CONFIGURATION VALIDATION
    # =================================================

    def validate_reference(self):

        codes = [
            row[0]
            for row in COMPETENCIES
        ]

        if len(codes) != len(set(codes)):

            raise CommandError(
                "Duplicate competency codes."
            )

        if len(SUCCESSORS) != len(set(SUCCESSORS)):

            raise CommandError(
                "Duplicate succeeding subject codes."
            )

        if SOURCE_SUBJECT_CODE in SUCCESSORS:

            raise CommandError(
                "The source subject cannot succeed itself."
            )

        if set(RELEVANCE_MATRIX) != set(codes):

            raise CommandError(
                "The relevance matrix does not match "
                "the competency definitions."
            )

        for code, name, description in COMPETENCIES:

            if not code or not name or not description:

                raise CommandError(
                    "Incomplete competency definition."
                )

            if code != code.strip().upper():

                raise CommandError(
                    f"Invalid competency code: {code}"
                )

        for code, weights in RELEVANCE_MATRIX.items():

            if len(weights) != len(SUCCESSORS):

                raise CommandError(
                    f"Invalid relevance row: {code}"
                )

            for relevance in weights:

                if type(relevance) is not int:

                    raise CommandError(
                        f"Invalid relevance type: {code}"
                    )

                if relevance not in (1, 2, 3):

                    raise CommandError(
                        f"Invalid relevance value: {code}"
                    )

        expected = len(COMPETENCIES) * len(SUCCESSORS)

        if len(IMPACTS) != expected:

            raise CommandError(
                "Incomplete competency impact matrix."
            )

        expected_impacts = {
            (code, successor, weight)
            for code, weights in RELEVANCE_MATRIX.items()
            for successor, weight
            in zip(SUCCESSORS, weights)
        }

        if set(IMPACTS) != expected_impacts:

            raise CommandError(
                "Impact configuration does not match "
                "the relevance matrix."
            )

    # =================================================
    # 02 | ACADEMIC REFERENCE RESOLUTION
    # =================================================

    def get_program(self):

        matches = list(
            AcademicProgram.objects
            .filter(code__iexact=PROGRAM_CODE)
            .order_by("pk")
        )

        if len(matches) != 1:

            raise CommandError(
                "Exactly one BSIT program is required. "
                "Run load_academic_catalog first."
            )

        return matches[0]

    def get_subject(self, program, code):

        matches = list(
            Subject.objects
            .filter(
                program=program,
                code__iexact=code,
            )
            .order_by("pk")
        )

        if len(matches) != 1:

            raise CommandError(
                f"Missing or ambiguous subject: {code}. "
                "Run load_academic_catalog first."
            )

        return matches[0]

    def get_prerequisites(self, program, source):

        relationships = {}

        for code in SUCCESSORS:

            successor = self.get_subject(
                program,
                code,
            )

            matches = list(
                SubjectPrerequisite.objects.filter(
                    prerequisite=source,
                    successor=successor,
                )
            )

            if len(matches) != 1:

                raise CommandError(
                    "Missing or ambiguous prerequisite: "
                    f"{source.code} -> {code}"
                )

            relationship = matches[0]

            relationship.full_clean()

            relationships[code] = relationship

        return relationships

    # =================================================
    # 03 | COMPETENCY IMPORT
    # =================================================

    def load_competencies(self, counters):

        competencies = {}

        for code, name, description in COMPETENCIES:

            matches = list(
                Competency.objects
                .select_for_update()
                .filter(code__iexact=code)
                .order_by("pk")
            )

            if len(matches) > 1:

                raise CommandError(
                    f"Ambiguous competency code: {code}"
                )

            if not matches:

                competency = Competency(
                    code=code,
                    name=name,
                    description=description,
                )

                competency.full_clean()
                competency.save()

                counters["competencies_created"] += 1

                self.stdout.write(
                    f"[NEW COMPETENCY] {code} - {name}"
                )

            else:

                competency = matches[0]

                actual = (
                    competency.code,
                    competency.name,
                    competency.description,
                )

                expected = (
                    code,
                    name,
                    description,
                )

                if actual != expected:

                    raise CommandError(
                        f"Conflicting competency: {code}. "
                        "Existing records will not "
                        "be overwritten."
                    )

                competency.full_clean()

                counters["competencies_existing"] += 1

                self.stdout.write(
                    f"[PRESERVED COMPETENCY] {code}"
                )

            competencies[code] = competency

        return competencies

    # =================================================
    # 04 | SUBJECT COMPETENCY MAPPINGS
    # =================================================

    def load_mappings(
        self,
        source,
        competencies,
        counters,
    ):

        mappings = {}

        for code, competency in competencies.items():

            matches = list(
                SubjectCompetency.objects.filter(
                    subject=source,
                    competency=competency,
                )
            )

            if len(matches) > 1:

                raise CommandError(
                    f"Duplicate subject mapping: {code}"
                )

            if not matches:

                mapping = SubjectCompetency(
                    subject=source,
                    competency=competency,
                )

                mapping.full_clean()
                mapping.save()

                counters["mappings_created"] += 1

                self.stdout.write(
                    f"[NEW MAPPING] {source.code} -> {code}"
                )

            else:

                mapping = matches[0]

                mapping.full_clean()

                counters["mappings_existing"] += 1

                self.stdout.write(
                    f"[PRESERVED MAPPING] "
                    f"{source.code} -> {code}"
                )

            mappings[code] = mapping

        return mappings

    # =================================================
    # 05 | COMPETENCY IMPACT RELATIONSHIPS
    # =================================================

    def load_impacts(
        self,
        mappings,
        relationships,
        counters,
    ):

        for code, successor, relevance in IMPACTS:

            mapping = mappings[code]

            prerequisite = relationships[successor]

            matches = list(
                CompetencyImpact.objects.filter(
                    prerequisite=prerequisite,
                    subject_competency=mapping,
                )
            )

            if len(matches) > 1:

                raise CommandError(
                    f"Duplicate impact: {code} -> {successor}"
                )

            if not matches:

                impact = CompetencyImpact(
                    prerequisite=prerequisite,
                    subject_competency=mapping,
                    relevance=relevance,
                )

                impact.full_clean()
                impact.save()

                counters["impacts_created"] += 1

                self.stdout.write(
                    f"[NEW IMPACT] {code} -> {successor} "
                    f"| Relevance: {relevance}"
                )

            else:

                impact = matches[0]

                if impact.relevance != relevance:

                    raise CommandError(
                        f"Conflicting impact relevance: "
                        f"{code} -> {successor}. "
                        "Existing relevance will not "
                        "be overwritten."
                    )

                impact.full_clean()

                counters["impacts_existing"] += 1

                self.stdout.write(
                    f"[PRESERVED IMPACT] "
                    f"{code} -> {successor}"
                )

    # =================================================
    # 06 | TRANSACTION AND EXECUTION
    # =================================================

    def handle(self, *args, **options):

        apply_changes = options["apply"]

        self.validate_reference()

        self.stdout.write(
            "\nPATHIMPACT COMPETENCY CATALOG"
        )

        self.stdout.write(
            f"Reference version: {REFERENCE_VERSION}"
        )

        self.stdout.write(
            f"Source subject: {SOURCE_SUBJECT_CODE}"
        )

        self.stdout.write(
            f"Competencies: {len(COMPETENCIES)}"
        )

        self.stdout.write(
            f"Impact relationships: {len(IMPACTS)}"
        )

        self.stdout.write(
            "Mode: APPLY"
            if apply_changes
            else "Mode: PREVIEW - changes will be rolled back"
        )

        counters = {
            "competencies_created": 0,
            "competencies_existing": 0,
            "mappings_created": 0,
            "mappings_existing": 0,
            "impacts_created": 0,
            "impacts_existing": 0,
        }

        try:

            with transaction.atomic():

                list(
                    AcademicProgram.objects
                    .select_for_update()
                    .order_by("pk")
                    .values_list("pk", flat=True)
                )

                program = self.get_program()

                source = self.get_subject(
                    program,
                    SOURCE_SUBJECT_CODE,
                )

                relationships = self.get_prerequisites(
                    program,
                    source,
                )

                competencies = self.load_competencies(
                    counters,
                )

                mappings = self.load_mappings(
                    source,
                    competencies,
                    counters,
                )

                self.load_impacts(
                    mappings,
                    relationships,
                    counters,
                )

                if not apply_changes:

                    transaction.set_rollback(True)

        except (ValidationError, IntegrityError) as error:

            raise CommandError(
                "Competency catalog validation failed. "
                f"Transaction rolled back: {error}"
            ) from error

        self.stdout.write("\nCOMPETENCY CATALOG SUMMARY")

        for label, count in counters.items():

            self.stdout.write(
                f"{label.replace('_', ' ').title()}: {count}"
            )

        self.stdout.write(
            f"\n{REFERENCE_DISCLAIMER}"
        )

        if apply_changes:

            self.stdout.write(
                self.style.SUCCESS(
                    "\nCompetency catalog saved successfully."
                )
            )

        else:

            self.stdout.write(
                self.style.SUCCESS(
                    "\nPreview passed. "
                    "No competency records were committed."
                )
            )
