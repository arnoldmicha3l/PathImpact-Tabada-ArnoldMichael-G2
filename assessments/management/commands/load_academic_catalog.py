
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

from assessments.curriculum_reference import (
    PROGRAM_CODE,
    PROGRAM_NAME,
    ACCEPTED_PROGRAM_NAMES,
    CURRICULUM_YEAR,
    SUBJECTS,
    PREREQUISITES,
    YEAR_LEVEL_REQUIREMENTS,
    PRIMARY_SUBJECT_CODE,
    DIRECT_SUCCESSORS,
)

from assessments.models import (
    AcademicProgram,
    Subject,
    SubjectPrerequisite,
)


class Command(BaseCommand):

    help = (
        "Validate or load the selected BSIT academic "
        "catalog while preserving existing records."
    )

    def add_arguments(self, parser):

        parser.add_argument(
            "--apply",
            action="store_true",
            help="Persist the validated academic reference.",
        )

    # =====================================================
    # 01 | REFERENCE VALIDATION
    # =====================================================

    def validate_reference(self):

        codes = [row[0] for row in SUBJECTS]
        code_set = set(codes)

        if len(codes) != len(code_set):

            raise CommandError(
                "Duplicate reference subject codes."
            )

        if len(PREREQUISITES) != len(set(PREREQUISITES)):

            raise CommandError(
                "Duplicate reference prerequisite relationships."
            )

        for code, name, year, semester, units in SUBJECTS:

            if not code or not name:

                raise CommandError(
                    "Subject code and name are required."
                )

            if code != code.strip().upper():

                raise CommandError(
                    f"Invalid subject code: {code}"
                )

            if len(code) > 20 or len(name) > 120:

                raise CommandError(
                    f"Subject field length exceeded: {code}"
                )

            if year not in (1, 2, 3, 4):

                raise CommandError(
                    f"Invalid year level: {code}"
                )

            if semester not in (1, 2, 3):

                raise CommandError(
                    f"Invalid semester: {code}"
                )

            if not isinstance(units, int) or units < 0:

                raise CommandError(
                    f"Invalid academic units: {code}"
                )

        graph = {
            code: []
            for code in codes
        }

        for source, target in PREREQUISITES:

            if source not in code_set or target not in code_set:

                raise CommandError(
                    f"Unknown subject: {source} -> {target}"
                )

            if source == target:

                raise CommandError(
                    f"Self-referencing prerequisite: {source}"
                )

            graph[source].append(target)

        visiting = set()
        visited = set()

        def visit(code):

            if code in visiting:

                raise CommandError(
                    f"Circular prerequisite detected: {code}"
                )

            if code in visited:

                return

            visiting.add(code)

            for successor in graph[code]:

                visit(successor)

            visiting.remove(code)
            visited.add(code)

        for code in codes:

            visit(code)

        for code, year in YEAR_LEVEL_REQUIREMENTS.items():

            if code not in code_set or year not in (1, 2, 3, 4):

                raise CommandError(
                    f"Invalid year-level requirement: {code}"
                )

        if PRIMARY_SUBJECT_CODE not in code_set:

            raise CommandError(
                "Primary analysis subject is missing."
            )

        actual_successors = {
            target
            for source, target in PREREQUISITES
            if source == PRIMARY_SUBJECT_CODE
        }

        if actual_successors != set(DIRECT_SUCCESSORS):

            raise CommandError(
                "Primary subject successors do not match "
                "the reference configuration."
            )

    # =====================================================
    # 02 | ACADEMIC PROGRAM
    # =====================================================

    def get_program(self, counters):

        matches = list(
            AcademicProgram.objects
            .select_for_update()
            .filter(code__iexact=PROGRAM_CODE)
            .order_by("pk")
        )

        if len(matches) > 1:

            raise CommandError(
                "Multiple matching BSIT programs exist."
            )

        if not matches:

            program = AcademicProgram(
                code=PROGRAM_CODE,
                name=PROGRAM_NAME,
            )

            program.full_clean()
            program.save()

            counters["program_created"] += 1

            self.stdout.write(
                f"[NEW PROGRAM] {program.code} - {program.name}"
            )

            return program

        program = matches[0]

        accepted_names = {
            name.strip().casefold()
            for name in ACCEPTED_PROGRAM_NAMES
        }

        if (
            program.code != PROGRAM_CODE
            or program.name.strip().casefold()
            not in accepted_names
        ):

            raise CommandError(
                "Existing BSIT program conflicts with "
                f"the reference: {program.code} - {program.name}"
            )

        counters["program_existing"] += 1

        self.stdout.write(
            f"[PRESERVED PROGRAM] "
            f"{program.code} - {program.name}"
        )

        return program

    # =====================================================
    # 03 | SUBJECT IMPORT
    # =====================================================

    def load_subjects(self, program, counters):

        subjects = {}

        for row in SUBJECTS:

            code, name, year, semester, units = row

            matches = list(
                Subject.objects
                .select_for_update()
                .filter(
                    program=program,
                    code__iexact=code,
                )
                .order_by("pk")
            )

            if len(matches) > 1:

                raise CommandError(
                    f"Multiple matching subjects: {code}"
                )

            if not matches:

                subject = Subject(
                    program=program,
                    code=code,
                    name=name,
                    year_level=year,
                    semester=semester,
                    units=units,
                )

                subject.full_clean()
                subject.save()

                counters["subjects_created"] += 1

                self.stdout.write(
                    f"[NEW SUBJECT] {code} - {name}"
                )

            else:

                subject = matches[0]

                actual = (
                    subject.code,
                    subject.name,
                    subject.year_level,
                    subject.semester,
                    subject.units,
                )

                if actual != row:

                    raise CommandError(
                        f"Existing subject {code} conflicts "
                        "with the academic reference. "
                        f"Existing: {actual!r}; "
                        f"Expected: {row!r}. "
                        "No changes will be committed."
                    )

                counters["subjects_existing"] += 1

                self.stdout.write(
                    f"[PRESERVED SUBJECT] {code}"
                )

            subjects[code] = subject

        return subjects

    # =====================================================
    # 04 | PREREQUISITE IMPORT
    # =====================================================

    def load_relationships(self, subjects, counters):

        for source, target in PREREQUISITES:

            prerequisite = subjects[source]
            successor = subjects[target]

            relationship = (
                SubjectPrerequisite.objects
                .filter(
                    prerequisite=prerequisite,
                    successor=successor,
                )
                .first()
            )

            if relationship is None:

                relationship = SubjectPrerequisite(
                    prerequisite=prerequisite,
                    successor=successor,
                )

                relationship.full_clean()
                relationship.save()

                counters["relationships_created"] += 1

                self.stdout.write(
                    f"[NEW LINK] {source} -> {target}"
                )

            else:

                relationship.full_clean()

                counters["relationships_existing"] += 1

                self.stdout.write(
                    f"[PRESERVED LINK] {source} -> {target}"
                )

    # =====================================================
    # 05 | TRANSACTION AND EXECUTION
    # =====================================================

    def handle(self, *args, **options):

        apply_changes = options["apply"]

        self.validate_reference()

        self.stdout.write(
            "\nPATHIMPACT ACADEMIC CATALOG"
        )

        self.stdout.write(
            f"Curriculum year: {CURRICULUM_YEAR}"
        )

        self.stdout.write(
            f"Reference subjects: {len(SUBJECTS)}"
        )

        self.stdout.write(
            f"Reference relationships: {len(PREREQUISITES)}"
        )

        self.stdout.write(
            "Mode: APPLY"
            if apply_changes
            else "Mode: PREVIEW - changes will be rolled back"
        )

        counters = {
            "program_created": 0,
            "program_existing": 0,
            "subjects_created": 0,
            "subjects_existing": 0,
            "relationships_created": 0,
            "relationships_existing": 0,
        }

        try:

            with transaction.atomic():

                list(
                    AcademicProgram.objects
                    .select_for_update()
                    .order_by("pk")
                    .values_list("pk", flat=True)
                )

                program = self.get_program(counters)

                subjects = self.load_subjects(
                    program,
                    counters,
                )

                self.load_relationships(
                    subjects,
                    counters,
                )

                if not apply_changes:

                    transaction.set_rollback(True)

        except (ValidationError, IntegrityError) as error:

            raise CommandError(
                "Academic catalog validation failed. "
                f"Transaction rolled back: {error}"
            ) from error

        self.stdout.write("\nCATALOG SUMMARY")

        for label, count in counters.items():

            self.stdout.write(
                f"{label.replace('_', ' ').title()}: {count}"
            )

        self.stdout.write(
            "\nExisting prototype records were not "
            "deleted or reassigned."
        )

        if apply_changes:

            self.stdout.write(
                self.style.SUCCESS(
                    "Academic catalog saved successfully."
                )
            )

        else:

            self.stdout.write(
                self.style.SUCCESS(
                    "Preview passed. "
                    "No reference records were committed."
                )
            )
