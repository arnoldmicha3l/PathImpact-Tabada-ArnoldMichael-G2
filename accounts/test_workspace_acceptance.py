
"""
PathImpact
Final Workspace Acceptance Tests

All database operations performed by this module
must run inside Django's isolated test database.
"""

from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import CustomUser


@override_settings(
    DEBUG=False,
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
)
class WorkspaceAcceptanceTests(TestCase):

    STUDENT_ROUTES = (
        "accounts:student_dashboard",
        "academic_pathway",
        "assessment_create",
        "assessment_index",
        "path_impact_analyzer",
        "readiness_results",
        "academic_visualization",
        "review_recommendations",
    )

    ADMINISTRATOR_ROUTES = (
        "accounts:administrator_dashboard",
        "accounts:programs",
        "accounts:subjects",
        "accounts:prerequisites",
        "accounts:competencies",
        "accounts:mappings",
        "accounts:impacts",
        "accounts:users",
        "accounts:assessment_reports",
        "accounts:analysis_rules",
    )

    @classmethod
    def setUpTestData(cls):

        cls.student = CustomUser.objects.create_user(
            username="acceptance_student",
            email="acceptance.student@example.com",
            password="Acceptance-Test-Student-2026!",
            role=CustomUser.Role.STUDENT,
        )

        cls.administrator = CustomUser.objects.create_user(
            username="acceptance_administrator",
            email="acceptance.admin@example.com",
            password="Acceptance-Test-Admin-2026!",
            role=CustomUser.Role.ADMINISTRATOR,
            is_staff=True,
        )

    def test_public_landing_page_available(self):

        response = self.client.get(
            reverse("home")
        )

        self.assertEqual(
            response.status_code,
            200,
        )

    def test_public_login_page_available(self):

        response = self.client.get(
            reverse("accounts:login")
        )

        self.assertEqual(
            response.status_code,
            200,
        )

    def test_public_registration_page_available(self):

        response = self.client.get(
            reverse("accounts:register")
        )

        self.assertEqual(
            response.status_code,
            200,
        )

    def test_guest_cannot_access_student_workspace(self):

        for name in self.STUDENT_ROUTES:

            with self.subTest(route=name):

                response = self.client.get(
                    reverse(name)
                )

                self.assertEqual(
                    response.status_code,
                    302,
                )

                self.assertTrue(
                    response.url.startswith(
                        reverse("accounts:login")
                    )
                )

    def test_guest_cannot_access_administrator_workspace(self):

        for name in self.ADMINISTRATOR_ROUTES:

            with self.subTest(route=name):

                response = self.client.get(
                    reverse(name)
                )

                self.assertEqual(
                    response.status_code,
                    302,
                )

                self.assertTrue(
                    response.url.startswith(
                        reverse("accounts:login")
                    )
                )

    def test_student_dashboard_available(self):

        self.client.force_login(
            self.student
        )

        response = self.client.get(
            reverse("accounts:student_dashboard")
        )

        self.assertEqual(
            response.status_code,
            200,
        )

    def test_student_profile_available(self):

        self.client.force_login(
            self.student
        )

        response = self.client.get(
            reverse("accounts:profile")
        )

        self.assertEqual(
            response.status_code,
            200,
        )

    def test_student_edit_profile_available(self):

        self.client.force_login(
            self.student
        )

        response = self.client.get(
            reverse("accounts:edit_profile")
        )

        self.assertEqual(
            response.status_code,
            200,
        )

    def test_student_cannot_access_administrator_pages(self):

        self.client.force_login(
            self.student
        )

        for name in self.ADMINISTRATOR_ROUTES:

            with self.subTest(route=name):

                response = self.client.get(
                    reverse(name)
                )

                self.assertEqual(
                    response.status_code,
                    403,
                )

    def test_student_cannot_export_administrator_reports(self):

        self.client.force_login(
            self.student
        )

        response = self.client.get(
            reverse(
                "accounts:assessment_reports_export"
            )
        )

        self.assertEqual(
            response.status_code,
            403,
        )

    def test_administrator_dashboard_available(self):

        self.client.force_login(
            self.administrator
        )

        response = self.client.get(
            reverse(
                "accounts:administrator_dashboard"
            )
        )

        self.assertEqual(
            response.status_code,
            200,
        )

    def test_administrator_management_pages_available(self):

        self.client.force_login(
            self.administrator
        )

        for name in self.ADMINISTRATOR_ROUTES:

            with self.subTest(route=name):

                response = self.client.get(
                    reverse(name)
                )

                self.assertEqual(
                    response.status_code,
                    200,
                )

    def test_administrator_cannot_access_student_analysis(self):

        self.client.force_login(
            self.administrator
        )

        routes = (
            "academic_pathway",
            "path_impact_analyzer",
            "readiness_results",
            "academic_visualization",
            "review_recommendations",
        )

        for name in routes:

            with self.subTest(route=name):

                response = self.client.get(
                    reverse(name)
                )

                self.assertEqual(
                    response.status_code,
                    403,
                )

    def test_invalid_url_returns_not_found(self):

        response = self.client.get(
            "/pathimpact-invalid-page-acceptance/"
        )

        self.assertEqual(
            response.status_code,
            404,
        )

    def test_legacy_opportunities_page_unavailable(self):

        self.client.force_login(
            self.student
        )

        response = self.client.get(
            "/opportunities/"
        )

        self.assertEqual(
            response.status_code,
            404,
        )

    def test_student_dashboard_has_no_legacy_links(self):

        self.client.force_login(
            self.student
        )

        response = self.client.get(
            reverse("accounts:student_dashboard")
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertNotContains(
            response,
            'href="/opportunities/',
        )

        self.assertNotContains(
            response,
            "My Applications",
        )

    def test_administrator_dashboard_has_no_legacy_links(self):

        self.client.force_login(
            self.administrator
        )

        response = self.client.get(
            reverse(
                "accounts:administrator_dashboard"
            )
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertNotContains(
            response,
            'href="/opportunities/',
        )

    def test_logout_requires_post(self):

        self.client.force_login(
            self.student
        )

        response = self.client.get(
            reverse("accounts:logout")
        )

        self.assertEqual(
            response.status_code,
            405,
        )

    def test_logout_removes_authenticated_session(self):

        self.client.force_login(
            self.student
        )

        response = self.client.post(
            reverse("accounts:logout")
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertNotIn(
            "_auth_user_id",
            self.client.session,
        )

        protected_response = self.client.get(
            reverse("accounts:student_dashboard")
        )

        self.assertEqual(
            protected_response.status_code,
            302,
        )
