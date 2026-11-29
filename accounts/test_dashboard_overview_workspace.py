from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from assessments.models import (
    AcademicProgram,
    Subject,
    AssessmentSession,
    AssessmentResponse,
    ReadinessResult,
    ReviewRecommendation,
)

from .models import StudentProfile


class DashboardOverviewWorkspaceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        User = get_user_model()

        cls.program = AcademicProgram.objects.create(
            code="PDO-TEST",
            name="Dashboard Overview Test Program",
        )

        cls.student = User.objects.create_user(
            username="pdo_student",
            email="pdo-student@example.test",
            password="TestPassword123!",
            role="student",
        )

        cls.other_student = User.objects.create_user(
            username="pdo_other",
            email="pdo-other@example.test",
            password="TestPassword123!",
            role="student",
        )

        for user in (
            cls.student,
            cls.other_student,
        ):

            StudentProfile.objects.update_or_create(
                user=user,
                defaults={
                    "program": cls.program,
                    "year_level": 2,
                },
            )

        Subject.objects.create(
            program=cls.program,
            code="PDO101",
            name="Dashboard Test Subject",
            year_level=1,
            semester=1,
            units=3,
        )

    def test_21_dashboard_requires_login(self):

        response = self.client.get(
            reverse(
                "accounts:student_dashboard"
            )
        )

        self.assertEqual(
            response.status_code,
            302,
        )

    def test_22_dashboard_renders_new_workspace(self):

        self.client.force_login(
            self.student
        )

        response = self.client.get(
            reverse(
                "accounts:student_dashboard"
            )
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertContains(
            response,
            "Academic evidence progress",
        )

        self.assertContains(
            response,
            "Academic workspaces",
        )

    def test_23_dashboard_excludes_other_student_assessments(self):

        from django.utils import timezone

        AssessmentSession.objects.create(
            user=self.other_student,
            completed_at=timezone.now(),
        )

        self.client.force_login(
            self.student
        )

        response = self.client.get(
            reverse(
                "accounts:student_dashboard"
            )
        )

        overview = response.context[
            "dashboard_overview"
        ]

        self.assertEqual(
            overview["completed_count"],
            0,
        )

        self.assertEqual(
            overview["recent_assessments"],
            [],
        )

    def test_24_dashboard_rejects_post(self):

        self.client.force_login(
            self.student
        )

        response = self.client.post(
            reverse(
                "accounts:student_dashboard"
            )
        )

        self.assertEqual(
            response.status_code,
            405,
        )

    def test_25_dashboard_does_not_modify_assessment_records(self):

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

        self.client.force_login(
            self.student
        )

        response = self.client.get(
            reverse(
                "accounts:student_dashboard"
            )
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        after = [
            model.objects.count()
            for model in models
        ]

        self.assertEqual(
            before,
            after,
        )
