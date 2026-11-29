from django.conf import settings
from django.contrib.staticfiles import finders
from django.test import Client, TestCase, SimpleTestCase
from django.urls import reverse, resolve
from django.contrib.auth import get_user_model

from assessments.models import (
    AssessmentSession,
    AssessmentResponse,
    ReadinessResult,
    ReviewRecommendation,
)


class FinalReleaseConfigurationTests(SimpleTestCase):

    def test_01_csrf_middleware_enabled(self):
        self.assertIn(
            "django.middleware.csrf.CsrfViewMiddleware",
            settings.MIDDLEWARE,
        )

    def test_02_authentication_middleware_enabled(self):
        self.assertIn(
            "django.contrib.auth.middleware.AuthenticationMiddleware",
            settings.MIDDLEWARE,
        )

    def test_03_session_cookie_http_only(self):
        self.assertTrue(
            settings.SESSION_COOKIE_HTTPONLY
        )

    def test_04_session_cookie_same_site(self):
        self.assertIn(
            settings.SESSION_COOKIE_SAMESITE,
            ["Lax", "Strict"],
        )

    def test_05_csrf_cookie_same_site(self):
        self.assertIn(
            settings.CSRF_COOKIE_SAMESITE,
            ["Lax", "Strict"],
        )

    def test_06_student_dashboard_route(self):
        name = "accounts:student_dashboard"

        self.assertEqual(
            resolve(reverse(name)).view_name,
            name,
        )

    def test_07_academic_management_route(self):
        name = "accounts:academic_management"

        self.assertEqual(
            resolve(reverse(name)).view_name,
            name,
        )

    def test_08_notification_route(self):
        name = "accounts:notifications"

        self.assertEqual(
            resolve(reverse(name)).view_name,
            name,
        )

    def test_09_onboarding_route(self):
        name = "accounts:onboarding_update"

        self.assertEqual(
            resolve(reverse(name)).view_name,
            name,
        )

    def test_10_visualization_route(self):
        name = "academic_visualization"

        self.assertEqual(
            resolve(reverse(name)).view_name,
            name,
        )

    def test_11_readiness_route(self):
        name = "readiness_results"

        self.assertEqual(
            resolve(reverse(name)).view_name,
            name,
        )

    def test_12_recommendations_route(self):
        name = "review_recommendations"

        self.assertEqual(
            resolve(reverse(name)).view_name,
            name,
        )

    def test_13_persistent_experience_assets(self):
        for asset in [
            "accounts/persistent_experience.css",
            "accounts/persistent_experience.js",
        ]:
            with self.subTest(asset=asset):
                self.assertIsNotNone(
                    finders.find(asset)
                )

    def test_14_responsive_assets(self):
        for asset in [
            "accounts/responsive_accessibility.css",
            "accounts/responsive_accessibility.js",
        ]:
            with self.subTest(asset=asset):
                self.assertIsNotNone(
                    finders.find(asset)
                )

    def test_15_academic_visualization_assets(self):
        for asset in [
            "accounts/curriculum_map.css",
            "accounts/curriculum_map.js",
        ]:
            with self.subTest(asset=asset):
                self.assertIsNotNone(
                    finders.find(asset)
                )


class FinalReleaseGuestSecurityTests(TestCase):

    def setUp(self):
        self.client = Client(
            enforce_csrf_checks=True
        )

    def assertProtected(self, response):
        self.assertIn(
            response.status_code,
            [302, 401, 403],
        )

    def test_16_guest_dashboard_protected(self):
        response = self.client.get(
            reverse("accounts:student_dashboard")
        )

        self.assertProtected(response)

    def test_17_guest_profile_protected(self):
        response = self.client.get(
            reverse("accounts:profile")
        )

        self.assertProtected(response)

    def test_18_guest_pathway_protected(self):
        response = self.client.get(
            reverse("academic_pathway")
        )

        self.assertProtected(response)

    def test_19_guest_assessment_selector_protected(self):
        response = self.client.get(
            reverse("assessment_create")
        )

        self.assertProtected(response)

    def test_20_guest_assessment_history_protected(self):
        response = self.client.get(
            reverse("assessment_index")
        )

        self.assertProtected(response)

    def test_21_guest_analyzer_protected(self):
        response = self.client.get(
            reverse("path_impact_analyzer")
        )

        self.assertProtected(response)

    def test_22_guest_readiness_protected(self):
        response = self.client.get(
            reverse("readiness_results")
        )

        self.assertProtected(response)

    def test_23_guest_visualization_protected(self):
        response = self.client.get(
            reverse("academic_visualization")
        )

        self.assertProtected(response)

    def test_24_guest_recommendations_protected(self):
        response = self.client.get(
            reverse("review_recommendations")
        )

        self.assertProtected(response)

    def test_25_guest_administrator_dashboard_protected(self):
        response = self.client.get(
            reverse("accounts:administrator_dashboard")
        )

        self.assertProtected(response)

    def test_26_guest_academic_management_protected(self):
        response = self.client.get(
            reverse("accounts:academic_management")
        )

        self.assertProtected(response)

    def test_27_guest_csv_export_protected(self):
        response = self.client.get(
            reverse("accounts:academic_management_export")
        )

        self.assertProtected(response)

        self.assertNotIn(
            "text/csv",
            response.get("Content-Type", ""),
        )

    def test_28_guest_notifications_protected(self):
        response = self.client.get(
            reverse("accounts:notifications")
        )

        self.assertProtected(response)

    def test_29_notification_post_requires_csrf(self):
        response = self.client.post(
            reverse(
                "accounts:notification_read",
                kwargs={"pk": 1},
            )
        )

        self.assertEqual(
            response.status_code,
            403,
        )

    def test_30_read_all_requires_csrf(self):
        response = self.client.post(
            reverse(
                "accounts:notifications_read_all"
            )
        )

        self.assertEqual(
            response.status_code,
            403,
        )

    def test_31_onboarding_requires_csrf(self):
        response = self.client.post(
            reverse("accounts:onboarding_update"),
            {"action": "complete"},
        )

        self.assertEqual(
            response.status_code,
            403,
        )

    def test_32_assessment_post_requires_csrf(self):
        response = self.client.post(
            reverse("assessment_create"),
            {"subject": 1},
        )

        self.assertEqual(
            response.status_code,
            403,
        )

    def test_33_guest_requests_do_not_create_assessments(self):
        before = AssessmentSession.objects.count()

        for route in [
            "assessment_create",
            "assessment_index",
            "academic_pathway",
            "path_impact_analyzer",
            "readiness_results",
            "academic_visualization",
            "review_recommendations",
        ]:
            self.client.get(reverse(route))

        self.assertEqual(
            AssessmentSession.objects.count(),
            before,
        )

    def test_34_guest_requests_do_not_create_responses(self):
        before = AssessmentResponse.objects.count()

        self.client.get(
            reverse("assessment_create")
        )

        self.client.post(
            reverse("assessment_create"),
            {"subject": 1},
        )

        self.assertEqual(
            AssessmentResponse.objects.count(),
            before,
        )

    def test_35_guest_requests_do_not_generate_results(self):
        readiness_before = (
            ReadinessResult.objects.count()
        )

        recommendations_before = (
            ReviewRecommendation.objects.count()
        )

        self.client.get(
            reverse("readiness_results")
        )

        self.client.get(
            reverse("review_recommendations")
        )

        self.assertEqual(
            ReadinessResult.objects.count(),
            readiness_before,
        )

        self.assertEqual(
            ReviewRecommendation.objects.count(),
            recommendations_before,
        )

    def test_36_guest_requests_do_not_create_users(self):
        User = get_user_model()

        before = User.objects.count()

        for route in [
            "accounts:student_dashboard",
            "accounts:notifications",
            "accounts:academic_management",
        ]:
            self.client.get(reverse(route))

        self.assertEqual(
            User.objects.count(),
            before,
        )

    def test_37_guest_head_request_protected(self):
        response = self.client.head(
            reverse("academic_pathway")
        )

        self.assertProtected(response)

    def test_38_guest_assessment_detail_protected(self):
        response = self.client.get(
            reverse(
                "assessment_detail",
                kwargs={"pk": 999999},
            )
        )

        self.assertProtected(response)

    def test_39_unknown_url_returns_not_found(self):
        response = self.client.get(
            "/phase25b-nonexistent-resource/"
        )

        self.assertEqual(
            response.status_code,
            404,
        )

    def test_40_public_homepage_available(self):
        response = self.client.get("/")

        self.assertEqual(
            response.status_code,
            200,
        )
