
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone

from assessments.competency_reference import (
    PROGRAM_CODE,
    SOURCE_SUBJECT_CODE,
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
    AssessmentSession,
    AssessmentResponse,
    ReadinessResult,
    ReviewRecommendation,
)


User = get_user_model()


class CompetencyReferenceTests(TestCase):

    # =================================================
    # 01 | TEST FIXTURES
    # =================================================

    @classmethod
    def setUpTestData(cls):

        call_command(
            "load_academic_catalog",
            apply=True,
            stdout=StringIO(),
        )

        cls.program = AcademicProgram.objects.get(
            code=PROGRAM_CODE,
        )

        cls.source = Subject.objects.get(
            program=cls.program,
            code=SOURCE_SUBJECT_CODE,
        )

        cls.prototype, _ = Subject.objects.get_or_create(
            program=cls.program,
            code="DB-FND",
            defaults={
                "name": "Database Foundations (prototype)",
            },
        )

        cls.student = User.objects.create_user(
            username="competency_reference_student",
            email="competency-reference@example.test",
            password="Competency-Test!9274",
            role="student",
        )

        cls.assessment = AssessmentSession.objects.create(
            user=cls.student,
            completed_at=timezone.now(),
        )

        for number, rating in enumerate(
            (2, 3, 4),
            start=1,
        ):

            competency = Competency.objects.create(
                code=f"TEST-IM1-{number}",
                name=f"Legacy test competency {number}",
                description="Legacy preservation test.",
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

    # =================================================
    # 02 | TEST HELPERS
    # =================================================

    def load_catalog(self, apply=False):

        output = StringIO()

        call_command(
            "load_competency_catalog",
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
            Competency,
            SubjectCompetency,
            CompetencyImpact,
        ))

    def assessment_snapshot(self):

        return self.snapshot((
            User,
            AssessmentSession,
            AssessmentResponse,
            ReadinessResult,
            ReviewRecommendation,
        ))

    # =================================================
    # 03 | REFERENCE CONFIGURATION
    # =================================================

    def test_competency_codes_are_unique(self):

        codes = [
            row[0]
            for row in COMPETENCIES
        ]

        self.assertEqual(len(codes), 8)

        self.assertEqual(
            len(codes),
            len(set(codes)),
        )

    def test_relevance_matrix_is_complete(self):

        self.assertEqual(len(SUCCESSORS), 6)

        self.assertEqual(len(IMPACTS), 48)

        for code, weights in RELEVANCE_MATRIX.items():

            self.assertEqual(
                len(weights),
                len(SUCCESSORS),
            )

            for relevance in weights:

                self.assertIn(
                    relevance,
                    (1, 2, 3),
                )

    # =================================================
    # 04 | PREVIEW AND IMPORT
    # =================================================

    def test_preview_does_not_persist_records(self):

        before = self.catalog_snapshot()

        assessments_before = self.assessment_snapshot()

        output = self.load_catalog()

        self.assertEqual(
            before,
            self.catalog_snapshot(),
        )

        self.assertEqual(
            assessments_before,
            self.assessment_snapshot(),
        )

        self.assertIn(
            "No competency records were committed",
            output,
        )

    def test_apply_creates_all_competencies(self):

        self.load_catalog(apply=True)

        for code, name, description in COMPETENCIES:

            competency = Competency.objects.get(
                code=code,
            )

            self.assertEqual(
                competency.name,
                name,
            )

            self.assertEqual(
                competency.description,
                description,
            )

    def test_apply_creates_subject_mappings(self):

        self.load_catalog(apply=True)

        for code, _, _ in COMPETENCIES:

            self.assertTrue(
                SubjectCompetency.objects.filter(
                    subject=self.source,
                    competency__code=code,
                ).exists()
            )

        self.assertEqual(
            SubjectCompetency.objects.filter(
                subject=self.source,
                competency__code__in=[
                    row[0]
                    for row in COMPETENCIES
                ],
            ).count(),
            8,
        )

    def test_apply_creates_correct_impact_weights(self):

        self.load_catalog(apply=True)

        for code, successor, relevance in IMPACTS:

            impact = CompetencyImpact.objects.get(
                prerequisite__prerequisite=self.source,
                prerequisite__successor__program=self.program,
                prerequisite__successor__code=successor,
                subject_competency__subject=self.source,
                subject_competency__competency__code=code,
            )

            self.assertEqual(
                impact.relevance,
                relevance,
            )

        self.assertEqual(
            CompetencyImpact.objects.filter(
                subject_competency__subject=self.source,
                subject_competency__competency__code__in=[
                    row[0]
                    for row in COMPETENCIES
                ],
            ).count(),
            48,
        )

    def test_loader_is_idempotent(self):

        self.load_catalog(apply=True)

        before = self.catalog_snapshot()

        self.load_catalog(apply=True)

        self.assertEqual(
            before,
            self.catalog_snapshot(),
        )

    # =================================================
    # 05 | EXISTING DATA PRESERVATION
    # =================================================

    def test_populated_assessments_are_preserved(self):

        self.assertEqual(
            AssessmentResponse.objects.filter(
                assessment=self.assessment,
            ).count(),
            3,
        )

        before = self.assessment_snapshot()

        self.load_catalog(apply=True)

        self.assertEqual(
            before,
            self.assessment_snapshot(),
        )

        ratings = list(
            AssessmentResponse.objects.filter(
                assessment=self.assessment,
            )
            .order_by("self_rating")
            .values_list(
                "self_rating",
                flat=True,
            )
        )

        self.assertEqual(
            ratings,
            [2, 3, 4],
        )

    def test_legacy_mappings_are_preserved(self):

        before = list(
            SubjectCompetency.objects.filter(
                subject=self.prototype,
            )
            .order_by("pk")
            .values()
        )

        self.assertGreaterEqual(
            len(before),
            3,
        )

        self.load_catalog(apply=True)

        after = list(
            SubjectCompetency.objects.filter(
                subject=self.prototype,
            )
            .order_by("pk")
            .values()
        )

        self.assertEqual(before, after)

    # =================================================
    # 06 | CONFLICT AND ROLLBACK
    # =================================================

    def test_missing_prerequisite_rejects_import(self):

        SubjectPrerequisite.objects.filter(
            prerequisite=self.source,
            successor__code="CSIT327",
        ).delete()

        before = self.catalog_snapshot()

        with self.assertRaises(CommandError):

            self.load_catalog(apply=True)

        self.assertEqual(
            before,
            self.catalog_snapshot(),
        )

    def test_conflicting_competency_rejects_import(self):

        Competency.objects.create(
            code="IM1-08",
            name="Conflicting competency",
            description="Existing conflicting definition.",
        )

        before = self.catalog_snapshot()

        with self.assertRaises(CommandError):

            self.load_catalog(apply=True)

        self.assertEqual(
            before,
            self.catalog_snapshot(),
        )

    def test_conflicting_impact_rejects_import(self):

        self.load_catalog(apply=True)

        impact = CompetencyImpact.objects.get(
            prerequisite__prerequisite=self.source,
            prerequisite__successor__code="CSIT327",
            subject_competency__competency__code="IM1-01",
        )

        CompetencyImpact.objects.filter(
            pk=impact.pk,
        ).update(
            relevance=1,
        )

        before = self.catalog_snapshot()

        with self.assertRaises(CommandError):

            self.load_catalog(apply=True)

        self.assertEqual(
            before,
            self.catalog_snapshot(),
        )

    def test_invalid_relevance_rejects_import(self):

        invalid = dict(RELEVANCE_MATRIX)

        invalid["IM1-01"] = (
            4, 3, 2, 1, 2, 1,
        )

        before = self.catalog_snapshot()

        with patch(
            "assessments.management.commands."
            "load_competency_catalog.RELEVANCE_MATRIX",
            invalid,
        ):

            with self.assertRaises(CommandError):

                self.load_catalog(apply=True)

        self.assertEqual(
            before,
            self.catalog_snapshot(),
        )

    def test_incomplete_matrix_rejects_import(self):

        invalid = dict(RELEVANCE_MATRIX)

        invalid.pop("IM1-08")

        before = self.catalog_snapshot()

        with patch(
            "assessments.management.commands."
            "load_competency_catalog.RELEVANCE_MATRIX",
            invalid,
        ):

            with self.assertRaises(CommandError):

                self.load_catalog(apply=True)

        self.assertEqual(
            before,
            self.catalog_snapshot(),
        )
