from decimal import Decimal
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, SimpleTestCase
from django.utils import timezone
from django.urls import reverse

from accounts.models import StudentProfile

from .consolidated_readiness import (
    build_consolidated_readiness,
    calculate_weighted_score,
)

from .models import (
    AcademicProgram,
    Subject,
    Competency,
    SubjectCompetency,
    SubjectPrerequisite,
    CompetencyImpact,
    AssessmentSession,
    AssessmentResponse,
    ReadinessResult,
    ReviewRecommendation,
)


class WeightedReadinessTests(SimpleTestCase):

    def test_weighted_average(self):
        evidence = [
            {"rating": 2, "relevance": 3},
            {"rating": 5, "relevance": 1},
        ]

        self.assertEqual(
            calculate_weighted_score(evidence),
            Decimal("2.75"),
        )

    def test_missing_rating_returns_none(self):
        evidence = [
            {"rating": 4, "relevance": 3},
            {"rating": None, "relevance": 2},
        ]

        self.assertIsNone(
            calculate_weighted_score(evidence)
        )

    def test_empty_evidence_returns_none(self):
        self.assertIsNone(
            calculate_weighted_score([])
        )

    def test_zero_weight_returns_none(self):
        self.assertIsNone(
            calculate_weighted_score([
                {"rating": 4, "relevance": 0},
            ])
        )

    def test_decimal_rounding(self):
        evidence = [
            {"rating": 4, "relevance": 2},
            {"rating": 3, "relevance": 1},
        ]

        self.assertEqual(
            calculate_weighted_score(evidence),
            Decimal("3.67"),
        )


class ConsolidatedReadinessTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        User = get_user_model()

        cls.program = AcademicProgram.objects.create(
            code="CR-TEST",
            name="Consolidated Readiness Program",
        )

        cls.other_program = AcademicProgram.objects.create(
            code="CR-OTHER",
            name="Other Readiness Program",
        )

        def create_student(label, program):

            user = User.objects.create_user(
                username=label,
                email=f"{label}@example.test",
                password="TestPassword123!",
                role="student",
            )

            StudentProfile.objects.update_or_create(
                user=user,
                defaults={
                    "program": program,
                    "year_level": 2,
                },
            )

            return user

        cls.student = create_student(
            "cr_student",
            cls.program,
        )

        cls.other_student = create_student(
            "cr_other",
            cls.program,
        )

        cls.first = Subject.objects.create(
            program=cls.program,
            code="CR101",
            name="Foundational Programming",
            year_level=1,
            semester=1,
            units=3,
        )

        cls.second = Subject.objects.create(
            program=cls.program,
            code="CR102",
            name="Foundational Databases",
            year_level=1,
            semester=2,
            units=3,
        )

        cls.target = Subject.objects.create(
            program=cls.program,
            code="CR201",
            name="Application Development",
            year_level=2,
            semester=1,
            units=3,
        )

        cls.other_subject = Subject.objects.create(
            program=cls.other_program,
            code="OTHER101",
            name="Other Program Subject",
            year_level=1,
            semester=1,
            units=3,
        )

        cls.first_competency = Competency.objects.create(
            code="CR-C01",
            name="Programming fundamentals",
            description="Apply programming concepts.",
        )

        cls.second_competency = Competency.objects.create(
            code="CR-C02",
            name="Database fundamentals",
            description="Apply database concepts.",
        )

        cls.first_mapping = SubjectCompetency.objects.create(
            subject=cls.first,
            competency=cls.first_competency,
        )

        cls.second_mapping = SubjectCompetency.objects.create(
            subject=cls.second,
            competency=cls.second_competency,
        )

        cls.other_mapping = SubjectCompetency.objects.create(
            subject=cls.other_subject,
            competency=cls.first_competency,
        )

        cls.first_link = SubjectPrerequisite.objects.create(
            prerequisite=cls.first,
            successor=cls.target,
        )

        cls.second_link = SubjectPrerequisite.objects.create(
            prerequisite=cls.second,
            successor=cls.target,
        )

        CompetencyImpact.objects.create(
            prerequisite=cls.first_link,
            subject_competency=cls.first_mapping,
            relevance=3,
        )

        CompetencyImpact.objects.create(
            prerequisite=cls.second_link,
            subject_competency=cls.second_mapping,
            relevance=1,
        )

    def record(
        self,
        mapping,
        rating,
        user=None,
        completed=True,
        days=0,
    ):

        assessment = AssessmentSession.objects.create(
            user=user or self.student,
            completed_at=(
                timezone.now() - timedelta(days=days)
                if completed else None
            ),
        )

        AssessmentResponse.objects.create(
            assessment=assessment,
            subject_competency=mapping,
            self_rating=rating,
        )

        return assessment

    def get_result(self):
        return build_consolidated_readiness(
            self.student
        )

    def get_target(self):
        return next(
            item
            for item in self.get_result()["results"]
            if item["subject"].pk == self.target.pk
        )

    def test_no_assessment_has_zero_coverage(self):
        result = self.get_result()

        self.assertEqual(result["coverage"], 0)
        self.assertEqual(result["rated_mapping_count"], 0)

    def test_missing_evidence_is_not_low_rating(self):
        result = self.get_target()

        self.assertIsNone(result["score"])
        self.assertEqual(result["gap_count"], 0)
        self.assertFalse(result["affected"])

    def test_combines_two_subjects(self):

        self.record(self.first_mapping, 2)
        self.record(self.second_mapping, 5)

        result = self.get_target()

        self.assertEqual(
            result["score"],
            Decimal("2.75"),
        )

        self.assertEqual(result["rated_count"], 2)
        self.assertTrue(result["affected"])

    def test_latest_rating_replaces_old_rating(self):

        self.record(
            self.first_mapping,
            1,
            days=5,
        )

        self.record(
            self.first_mapping,
            5,
        )

        self.record(
            self.second_mapping,
            5,
        )

        result = self.get_target()

        self.assertEqual(
            result["score"],
            Decimal("5.00"),
        )

        self.assertEqual(result["gap_count"], 0)

    def test_duplicate_attempts_not_double_counted(self):

        self.record(self.first_mapping, 3, days=2)
        self.record(self.first_mapping, 4)

        result = self.get_result()

        self.assertEqual(
            result["rated_mapping_count"],
            1,
        )

    def test_incomplete_attempt_is_ignored(self):

        self.record(
            self.first_mapping,
            1,
            completed=False,
        )

        self.assertEqual(
            self.get_result()["rated_mapping_count"],
            0,
        )

    def test_other_student_evidence_is_private(self):

        self.record(
            self.first_mapping,
            1,
            user=self.other_student,
        )

        self.assertEqual(
            self.get_result()["rated_mapping_count"],
            0,
        )

    def test_other_program_evidence_is_excluded(self):

        self.record(
            self.other_mapping,
            5,
        )

        self.assertEqual(
            self.get_result()["rated_mapping_count"],
            0,
        )

    def test_partial_evidence_can_identify_known_gap(self):

        self.record(
            self.first_mapping,
            2,
        )

        result = self.get_target()

        self.assertIsNone(result["score"])
        self.assertTrue(result["affected"])
        self.assertEqual(result["missing_count"], 1)

    def test_priority_score_uses_existing_gap_formula(self):

        self.record(
            self.first_mapping,
            2,
        )

        recommendations = self.get_result()[
            "recommendations"
        ]

        self.assertEqual(
            recommendations[0]["priority_score"],
            9,
        )

    def test_no_gap_does_not_create_recommendation(self):

        self.record(self.first_mapping, 4)
        self.record(self.second_mapping, 5)

        self.assertEqual(
            self.get_result()["recommendations"],
            [],
        )

    def test_unconfigured_relationship_blocks_score(self):

        third = Subject.objects.create(
            program=self.program,
            code="CR103",
            name="Additional prerequisite",
        )

        SubjectPrerequisite.objects.create(
            prerequisite=third,
            successor=self.target,
        )

        self.record(self.first_mapping, 5)
        self.record(self.second_mapping, 5)

        result = self.get_target()

        self.assertIsNone(result["score"])
        self.assertEqual(
            result["unconfigured_links"],
            1,
        )

    def test_analysis_does_not_write_saved_results(self):

        self.record(self.first_mapping, 2)

        models = (
            AssessmentSession,
            AssessmentResponse,
            ReadinessResult,
            ReviewRecommendation,
        )

        before = [
            model.objects.count()
            for model in models
        ]

        self.get_result()
        self.get_result()

        after = [
            model.objects.count()
            for model in models
        ]

        self.assertEqual(before, after)

    def test_readiness_workspace_renders(self):

        self.client.force_login(self.student)

        response = self.client.get(
            reverse("readiness_results")
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertContains(
            response,
            "Consolidated Academic Readiness",
        )

    def test_readiness_workspace_requires_login(self):

        response = self.client.get(
            reverse("readiness_results")
        )

        self.assertEqual(
            response.status_code,
            302,
        )
