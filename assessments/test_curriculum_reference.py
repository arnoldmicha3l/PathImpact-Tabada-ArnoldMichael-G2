
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone

from assessments.curriculum_reference import (
    PROGRAM_CODE,
    PROGRAM_NAME,
    OFFICIAL_PROGRAM_NAME,
    SUBJECTS,
    PREREQUISITES,
    PRIMARY_SUBJECT_CODE,
    DIRECT_SUCCESSORS,
)

from assessments.models import (
    AcademicProgram,
    Subject,
    SubjectPrerequisite,
    Competency,
    SubjectCompetency,
    AssessmentSession,
    AssessmentResponse,
    CompetencyImpact,
    ReadinessResult,
    ReviewRecommendation,
)


User = get_user_model()


class CurriculumReferenceTests(TestCase):

    # =====================================================
    # 01 | POPULATED TEST FIXTURES
    # =====================================================

    @classmethod
    def setUpTestData(cls):

        cls.program, _ = (
            AcademicProgram.objects.get_or_create(
                code=PROGRAM_CODE,
                defaults={
                    "name": PROGRAM_NAME,
                },
            )
        )

        cls.prototype, _ = Subject.objects.get_or_create(
            program=cls.program,
            code="DB-FND",
            defaults={
                "name": "Database Foundations (prototype)",
            },
        )

        cls.student = User.objects.create_user(
            username="curriculum_test_student",
            email="curriculum-student@example.test",
            password="Curriculum-Test!9274",
            role="student",
        )

        cls.assessment = AssessmentSession.objects.create(
            user=cls.student,
            completed_at=timezone.now(),
        )

        fixture_competencies = (
            (
                "TEST-CAT-01",
                "Test database keys",
                2,
            ),
            (
                "TEST-CAT-02",
                "Test database relationships",
                3,
            ),
            (
                "TEST-CAT-03",
                "Test database queries",
                4,
            ),
        )

        for code, name, rating in fixture_competencies:

            competency = Competency.objects.create(
                code=code,
                name=name,
                description=(
                    "Isolated curriculum preservation "
                    "test competency."
                ),
            )

            mapping = SubjectCompetency.objects.create(
                subject=cls.prototype,
                competency=competency,
            )

            AssessmentResponse.objects.create(
                assessment=cls.assessment,
                subject_competency=mapping,
                self_rating=rating,
            )

    # =====================================================
    # 02 | TEST HELPERS
    # =====================================================

    def load_catalog(self, apply=False):

        output = StringIO()

        call_command(
            "load_academic_catalog",
            apply=apply,
            stdout=output,
        )

        return output.getvalue()

    def snapshot(self, models):

        return {
            model._meta.label: list(
                model.objects
                .order_by("pk")
                .values()
            )
            for model in models
        }

    def catalog_snapshot(self):

        return self.snapshot((
            AcademicProgram,
            Subject,
            SubjectPrerequisite,
        ))

    def student_snapshot(self):

        return self.snapshot((
            User,
            AssessmentSession,
            AssessmentResponse,
            Competency,
            SubjectCompetency,
            CompetencyImpact,
            ReadinessResult,
            ReviewRecommendation,
        ))

    # =====================================================
    # 03 | REFERENCE CONFIGURATION TESTS
    # =====================================================

    def test_reference_subject_codes_are_unique(self):

        codes = [row[0] for row in SUBJECTS]

        self.assertEqual(
            len(codes),
            len(set(codes)),
        )

    def test_reference_relationships_use_known_subjects(self):

        codes = {
            row[0]
            for row in SUBJECTS
        }

        for source, target in PREREQUISITES:

            self.assertIn(source, codes)
            self.assertIn(target, codes)
            self.assertNotEqual(source, target)

    def test_reference_relationships_are_unique(self):

        self.assertEqual(
            len(PREREQUISITES),
            len(set(PREREQUISITES)),
        )

    def test_primary_subject_has_expected_successors(self):

        actual = {
            target
            for source, target in PREREQUISITES
            if source == PRIMARY_SUBJECT_CODE
        }

        expected = {
            "CSIT321",
            "CSIT327",
            "CSITELEC1",
            "IT317",
            "IT365",
            "ITFREEEL1",
        }

        self.assertEqual(actual, expected)
        self.assertEqual(set(DIRECT_SUCCESSORS), expected)

    # =====================================================
    # 04 | PREVIEW AND IMPORT TESTS
    # =====================================================

    def test_preview_does_not_persist_records(self):

        before = self.catalog_snapshot()
        student_before = self.student_snapshot()

        output = self.load_catalog()

        self.assertEqual(
            before,
            self.catalog_snapshot(),
        )

        self.assertEqual(
            student_before,
            self.student_snapshot(),
        )

        self.assertIn(
            "No reference records were committed",
            output,
        )

    def test_apply_creates_reference_subjects(self):

        self.load_catalog(apply=True)

        for code, name, year, semester, units in SUBJECTS:

            subject = Subject.objects.get(
                program=self.program,
                code=code,
            )

            self.assertEqual(subject.name, name)
            self.assertEqual(subject.year_level, year)
            self.assertEqual(subject.semester, semester)
            self.assertEqual(subject.units, units)

    def test_apply_creates_reference_relationships(self):

        self.load_catalog(apply=True)

        for source, target in PREREQUISITES:

            self.assertTrue(
                SubjectPrerequisite.objects.filter(
                    prerequisite__program=self.program,
                    successor__program=self.program,
                    prerequisite__code=source,
                    successor__code=target,
                ).exists()
            )

    def test_loader_is_idempotent(self):

        self.load_catalog(apply=True)

        before = self.catalog_snapshot()

        self.load_catalog(apply=True)

        self.assertEqual(
            before,
            self.catalog_snapshot(),
        )

    # =====================================================
    # 05 | EXISTING DATA PRESERVATION
    # =====================================================

    def test_existing_program_is_preserved(self):

        before = AcademicProgram.objects.filter(
            pk=self.program.pk
        ).values().get()

        self.load_catalog(apply=True)

        after = AcademicProgram.objects.filter(
            pk=self.program.pk
        ).values().get()

        self.assertEqual(before, after)

    def test_official_program_name_is_also_accepted(self):

        AcademicProgram.objects.filter(
            pk=self.program.pk
        ).update(
            name=OFFICIAL_PROGRAM_NAME
        )

        self.load_catalog(apply=True)

        self.program.refresh_from_db()

        self.assertEqual(
            self.program.name,
            OFFICIAL_PROGRAM_NAME,
        )

    def test_existing_prototype_is_preserved(self):

        before = Subject.objects.filter(
            pk=self.prototype.pk
        ).values().get()

        self.load_catalog(apply=True)

        after = Subject.objects.filter(
            pk=self.prototype.pk
        ).values().get()

        self.assertEqual(before, after)

    def test_populated_assessment_records_are_unchanged(self):

        self.assertTrue(
            AssessmentSession.objects.filter(
                pk=self.assessment.pk,
                user=self.student,
            ).exists()
        )

        self.assertEqual(
            AssessmentResponse.objects.filter(
                assessment=self.assessment,
            ).count(),
            3,
        )

        before = self.student_snapshot()

        self.load_catalog(apply=True)

        self.assertEqual(
            before,
            self.student_snapshot(),
        )

        ratings = list(
            AssessmentResponse.objects
            .filter(assessment=self.assessment)
            .order_by("self_rating")
            .values_list("self_rating", flat=True)
        )

        self.assertEqual(ratings, [2, 3, 4])

    # =====================================================
    # 06 | CONFLICT AND ROLLBACK TESTS
    # =====================================================

    def test_conflicting_program_is_rejected(self):

        AcademicProgram.objects.filter(
            pk=self.program.pk
        ).update(
            name="Unrecognized academic program"
        )

        before = self.catalog_snapshot()

        with self.assertRaises(CommandError):

            self.load_catalog(apply=True)

        self.assertEqual(
            before,
            self.catalog_snapshot(),
        )

    def test_conflicting_subject_rolls_back_import(self):

        Subject.objects.create(
            program=self.program,
            code="CSIT226",
            name="Conflicting subject",
            year_level=2,
            semester=2,
            units=3,
        )

        before = self.catalog_snapshot()
        student_before = self.student_snapshot()

        with self.assertRaises(CommandError):

            self.load_catalog(apply=True)

        self.assertEqual(
            before,
            self.catalog_snapshot(),
        )

        self.assertEqual(
            student_before,
            self.student_snapshot(),
        )

    def test_unknown_reference_subject_is_rejected(self):

        before = self.catalog_snapshot()

        invalid = PREREQUISITES + (
            ("UNKNOWN", "CSIT226"),
        )

        with patch(
            "assessments.management.commands."
            "load_academic_catalog.PREREQUISITES",
            invalid,
        ):

            with self.assertRaises(CommandError):

                self.load_catalog(apply=True)

        self.assertEqual(
            before,
            self.catalog_snapshot(),
        )

    def test_circular_reference_is_rejected(self):

        before = self.catalog_snapshot()

        circular = PREREQUISITES + (
            ("CSIT226", "CSIT121"),
        )

        with patch(
            "assessments.management.commands."
            "load_academic_catalog.PREREQUISITES",
            circular,
        ):

            with self.assertRaises(CommandError):

                self.load_catalog(apply=True)

        self.assertEqual(
            before,
            self.catalog_snapshot(),
        )

    def test_existing_cycle_conflict_rolls_back_import(self):

        self.load_catalog(apply=True)

        source = Subject.objects.get(
            program=self.program,
            code="CSIT121",
        )

        target = Subject.objects.get(
            program=self.program,
            code="CSIT122",
        )

        SubjectPrerequisite.objects.filter(
            prerequisite=source,
            successor=target,
        ).delete()

        SubjectPrerequisite.objects.create(
            prerequisite=target,
            successor=source,
        )

        before = self.catalog_snapshot()

        with self.assertRaises(CommandError):

            self.load_catalog(apply=True)

        self.assertEqual(
            before,
            self.catalog_snapshot(),
        )
