
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import StudentProfile

from .eligibility import (
    get_assessment_eligibility,
    get_assessment_catalog,
)

from .models import (
    AcademicProgram,
    AssessmentSession,
    AssessmentResponse,
    ReadinessResult,
    ReviewRecommendation,
)

from .result_services import generate_assessment_results


User = get_user_model()


class AcademicWorkspaceTests(TestCase):

    # =====================================================
    # 01 | TEST DATA SETUP
    # =====================================================

    @classmethod
    def setUpTestData(cls):

        call_command("load_academic_catalog", apply=True)
        call_command("load_competency_catalog", apply=True)

        cls.program = AcademicProgram.objects.get(
            code="BSIT"
        )

        cls.student = User.objects.create_user(
            username="workspace_student",
            email="workspace@example.test",
            password="Workspace-Test!9274",
            role="student",
        )

        cls.other_student = User.objects.create_user(
            username="workspace_other",
            email="workspace-other@example.test",
            password="Workspace-Test!9274",
            role="student",
        )

        cls.administrator = User.objects.create_user(
            username="workspace_admin",
            email="workspace-admin@example.test",
            password="Workspace-Test!9274",
            role="administrator",
        )

        StudentProfile.objects.create(
            user=cls.student,
            program=cls.program,
            year_level=3,
        )

        eligibility = get_assessment_eligibility(
            cls.student
        )

        cls.mappings = list(
            get_assessment_catalog(eligibility)
        )

        cls.assessment = AssessmentSession.objects.create(
            user=cls.student,
            completed_at=timezone.now(),
        )

        AssessmentResponse.objects.bulk_create([
            AssessmentResponse(
                assessment=cls.assessment,
                subject_competency=mapping,
                self_rating=2,
            )
            for mapping in cls.mappings
        ])

        generate_assessment_results(
            user=cls.student,
            assessment_id=cls.assessment.pk,
        )

    def setUp(self):

        self.client.force_login(self.student)

    # =====================================================
    # 02 | ASSESSMENT ELIGIBILITY
    # =====================================================

    def test_eligible_student_has_eight_competencies(self):

        eligibility = get_assessment_eligibility(
            self.student
        )

        self.assertTrue(eligibility.allowed)

        self.assertEqual(
            eligibility.subject.code,
            "CSIT226",
        )

        self.assertEqual(
            get_assessment_catalog(eligibility).count(),
            8,
        )

    def test_missing_profile_blocks_eligibility(self):

        eligibility = get_assessment_eligibility(
            self.other_student
        )

        self.assertFalse(eligibility.allowed)

        self.assertEqual(
            eligibility.status,
            "profile_required",
        )

    def test_administrator_is_not_eligible(self):

        eligibility = get_assessment_eligibility(
            self.administrator
        )

        self.assertFalse(eligibility.allowed)

    # =====================================================
    # 03 | COMPETENCY SELF-ASSESSMENT
    # =====================================================

    def test_new_assessment_displays_im1(self):

        response = self.client.get(
            reverse("assessment_create"), {"subject": get_assessment_eligibility(self.student).subject.pk}
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertContains(
            response,
            "CSIT226",
        )

        self.assertEqual(
            response.context["competency_count"],
            8,
        )

    def test_valid_assessment_generates_results(self):

        data = {
            f"rating_{mapping.pk}": "2"
            for mapping in self.mappings
        }

        response = self.client.post(
            reverse("assessment_create"),
            {**(data), "subject": get_assessment_eligibility(self.student).subject.pk},
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        latest = AssessmentSession.objects.filter(
            user=self.student
        ).order_by("-pk").first()

        self.assertNotEqual(
            latest.pk,
            self.assessment.pk,
        )

        self.assertEqual(
            latest.responses.count(),
            8,
        )

        self.assertEqual(
            ReadinessResult.objects.filter(
                assessment=latest
            ).count(),
            6,
        )

        self.assertEqual(
            ReviewRecommendation.objects.filter(
                response__assessment=latest
            ).count(),
            48,
        )

    def test_incomplete_assessment_is_rejected(self):

        before = AssessmentSession.objects.count()

        response = self.client.post(
            reverse("assessment_create"),
            {**({
                f"rating_{self.mappings[0].pk}": "2"
            }), "subject": get_assessment_eligibility(self.student).subject.pk},
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            AssessmentSession.objects.count(),
            before,
        )

    def test_invalid_rating_is_rejected(self):

        before = AssessmentSession.objects.count()

        data = {
            f"rating_{mapping.pk}": "2"
            for mapping in self.mappings
        }

        data[f"rating_{self.mappings[0].pk}"] = "6"

        response = self.client.post(
            reverse("assessment_create"),
            {**(data), "subject": get_assessment_eligibility(self.student).subject.pk},
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            AssessmentSession.objects.count(),
            before,
        )

    def test_missing_profile_blocks_new_assessment_post(self):

        self.client.force_login(
            self.other_student
        )

        before = AssessmentSession.objects.count()

        response = self.client.post(
            reverse("assessment_create"),
            {
                f"rating_{mapping.pk}": "2"
                for mapping in self.mappings
            },
        )

        self.assertEqual(
            response.status_code,
            403,
        )

        self.assertEqual(
            AssessmentSession.objects.count(),
            before,
        )

    # =====================================================
    # 04 | ANALYTICAL MODULES
    # =====================================================

    def test_all_analysis_modules_render(self):

        routes = (
            "path_impact_analyzer",
            "readiness_results",
            "academic_visualization",
            "review_recommendations",
        )

        for route in routes:

            with self.subTest(route=route):

                response = self.client.get(
                    reverse(route),
                    {
                        "assessment": self.assessment.pk
                    },
                )

                self.assertEqual(
                    response.status_code,
                    200,
                )

                self.assertTemplateUsed(
                    response,
                    "assessments/analysis_workspace.html",
                )

                self.assertEqual(
                    response.context["analysis"][
                        "gap_count"
                    ],
                    8,
                )

                self.assertEqual(
                    response.context["analysis"][
                        "affected_subject_count"
                    ],
                    6,
                )

    # =====================================================
    # 05 | ACCESS CONTROL AND SECURITY
    # =====================================================

    def test_other_student_cannot_access_analysis(self):

        self.client.force_login(
            self.other_student
        )

        for route in (
            "path_impact_analyzer",
            "readiness_results",
            "academic_visualization",
            "review_recommendations",
        ):

            with self.subTest(route=route):

                response = self.client.get(
                    reverse(route),
                    {
                        "assessment": self.assessment.pk
                    },
                )

                self.assertEqual(
                    response.status_code,
                    404,
                )

    def test_administrator_cannot_access_student_analysis(self):

        self.client.force_login(
            self.administrator
        )

        for route in (
            "path_impact_analyzer",
            "readiness_results",
            "academic_visualization",
            "review_recommendations",
        ):

            with self.subTest(route=route):

                response = self.client.get(
                    reverse(route)
                )

                self.assertEqual(
                    response.status_code,
                    403,
                )

    def test_guest_is_redirected_to_login(self):

        self.client.logout()

        response = self.client.get(
            reverse("path_impact_analyzer")
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertIn(
            reverse("accounts:login"),
            response.url,
        )

    # =====================================================
    # 06 | DATA INTEGRITY
    # =====================================================

    def test_analysis_get_does_not_modify_saved_results(self):

        before = list(
            ReadinessResult.objects.filter(
                assessment=self.assessment
            ).order_by("pk").values()
        )

        response = self.client.get(
            reverse("readiness_results"),
            {
                "assessment": self.assessment.pk
            },
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        after = list(
            ReadinessResult.objects.filter(
                assessment=self.assessment
            ).order_by("pk").values()
        )

        self.assertEqual(
            before,
            after,
        )

    # =====================================================
    # 07 | STUDENT DASHBOARD
    # =====================================================

    def test_dashboard_displays_latest_analysis(self):

        response = self.client.get(
            reverse("accounts:student_dashboard")
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            response.context["analysis"][
                "gap_count"
            ],
            8,
        )

        self.assertEqual(
            response.context["analysis"][
                "affected_subject_count"
            ],
            6,
        )

        self.assertContains(
            response,
            "Path Impact Analyzer",
        )

    def test_dashboard_without_assessment(self):

        self.client.force_login(
            self.other_student
        )

        response = self.client.get(
            reverse("accounts:student_dashboard")
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            response.context["assessment_count"],
            0,
        )

        self.assertIsNone(
            response.context["analysis"]
        )


from .eligibility import get_assessment_eligibility
