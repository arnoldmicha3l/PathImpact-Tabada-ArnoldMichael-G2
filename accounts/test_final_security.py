
"""
PathImpact - Final Security Regression

Verifies academic workspace access restrictions,
legacy route isolation, session protection,
and CSRF enforcement.
"""

from django.test import Client, TestCase, override_settings
from django.urls import reverse

from accounts.models import CustomUser


@override_settings(
    DEBUG=False,
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
)
class FinalSecurityTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = CustomUser.objects.create_user(
            username="final_security_student",
            email="final.student@example.com",
            password="Final-Test-Student-2026!",
            role=CustomUser.Role.STUDENT,
        )

        cls.administrator = CustomUser.objects.create_user(
            username="final_security_admin",
            email="final.admin@example.com",
            password="Final-Test-Admin-2026!",
            role=CustomUser.Role.ADMINISTRATOR,
            is_staff=True,
        )

    def test_guest_cannot_export_assessment_reports(self):

        response = self.client.get(
            reverse(
                "accounts:assessment_reports_export"
            )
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

    def test_student_cannot_open_administrator_user_detail(self):

        self.client.force_login(self.student)

        response = self.client.get(
            reverse(
                "accounts:user_detail",
                kwargs={"pk": self.administrator.pk},
            )
        )

        self.assertEqual(
            response.status_code,
            403,
        )

    def test_student_cannot_open_administrator_create_pages(self):

        self.client.force_login(self.student)

        routes = (
            "accounts:program_create",
            "accounts:subject_create",
            "accounts:prerequisite_create",
            "accounts:competency_create",
            "accounts:mapping_create",
            "accounts:impact_create",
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

    def test_student_cannot_submit_administrator_create_forms(self):

        self.client.force_login(self.student)

        routes = (
            "accounts:program_create",
            "accounts:subject_create",
            "accounts:prerequisite_create",
            "accounts:competency_create",
            "accounts:mapping_create",
            "accounts:impact_create",
        )

        for name in routes:

            with self.subTest(route=name):

                response = self.client.post(
                    reverse(name),
                    {},
                )

                self.assertEqual(
                    response.status_code,
                    403,
                )

    def test_logout_without_csrf_token_is_rejected(self):

        client = Client(
            enforce_csrf_checks=True
        )

        client.force_login(self.student)

        response = client.post(
            reverse("accounts:logout")
        )

        self.assertEqual(
            response.status_code,
            403,
        )

        self.assertIn(
            "_auth_user_id",
            client.session,
        )

    def test_profile_update_without_csrf_token_is_rejected(self):

        client = Client(
            enforce_csrf_checks=True
        )

        client.force_login(self.student)

        response = client.post(
            reverse("accounts:edit_profile"),
            {},
        )

        self.assertEqual(
            response.status_code,
            403,
        )

    def test_assessment_submission_without_csrf_token_is_rejected(self):

        client = Client(
            enforce_csrf_checks=True
        )

        client.force_login(self.student)

        response = client.post(
            reverse("assessment_create"),
            {},
        )

        self.assertEqual(
            response.status_code,
            403,
        )

    def test_administrator_submission_without_csrf_token_is_rejected(self):

        client = Client(
            enforce_csrf_checks=True
        )

        client.force_login(
            self.administrator
        )

        response = client.post(
            reverse("accounts:program_create"),
            {},
        )

        self.assertEqual(
            response.status_code,
            403,
        )

    def test_legacy_routes_unavailable_for_administrator(self):

        self.client.force_login(
            self.administrator
        )

        paths = (
            "/opportunities/",
            "/opportunities/new/",
            "/opportunities/applications/",
            "/opportunities/review/",
        )

        for path in paths:

            with self.subTest(path=path):

                response = self.client.get(path)

                self.assertEqual(
                    response.status_code,
                    404,
                )

    def test_unknown_page_does_not_expose_traceback(self):

        response = self.client.get(
            "/pathimpact-security-unknown-page/"
        )

        self.assertEqual(
            response.status_code,
            404,
        )

        self.assertNotContains(
            response,
            "Traceback (most recent call last)",
            status_code=404,
        )

        self.assertNotContains(
            response,
            "DJANGO_SECRET_KEY",
            status_code=404,
        )
