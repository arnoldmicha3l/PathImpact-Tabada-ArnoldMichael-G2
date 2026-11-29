from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import StudentProfile

from .models import (
    AcademicProgram,
    Subject,
    AssessmentSession,
    AssessmentResponse,
    ReadinessResult,
    ReviewRecommendation,
)


class ReviewPlanWorkspaceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        User = get_user_model()

        cls.program = AcademicProgram.objects.create(
            code="RP-TEST",
            name="Review Plan Test Program",
        )

        cls.student = User.objects.create_user(
            username="rp_student",
            email="rp-student@example.test",
            password="TestPassword123!",
            role="student",
        )

        StudentProfile.objects.update_or_create(
            user=cls.student,
            defaults={
                "program": cls.program,
                "year_level": 2,
            },
        )

        Subject.objects.create(
            program=cls.program,
            code="RP101",
            name="Review Plan Subject",
            year_level=1,
            semester=1,
            units=3,
        )

    def test_workspace_requires_authentication(self):

        response = self.client.get(
            reverse("review_recommendations")
        )

        self.assertEqual(
            response.status_code,
            302,
        )

    def test_workspace_renders_without_assessment(self):

        self.client.force_login(
            self.student
        )

        response = self.client.get(
            reverse("review_recommendations")
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertContains(
            response,
            "Your Academic Review Plan",
        )

        self.assertContains(
            response,
            "Your review plan starts here",
        )

    def test_workspace_contains_review_plan_context(self):

        self.client.force_login(
            self.student
        )

        response = self.client.get(
            reverse("review_recommendations")
        )

        self.assertEqual(
            response.context["review_plan"]["program"],
            self.program,
        )

        self.assertEqual(
            response.context["review_plan"]["task_count"],
            0,
        )

    def test_workspace_rejects_post(self):

        self.client.force_login(
            self.student
        )

        response = self.client.post(
            reverse("review_recommendations")
        )

        self.assertEqual(
            response.status_code,
            405,
        )

    def test_workspace_does_not_modify_saved_results(self):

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
            reverse("review_recommendations")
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
