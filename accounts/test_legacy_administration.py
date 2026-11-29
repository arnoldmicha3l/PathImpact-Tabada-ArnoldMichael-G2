
"""
PathImpact - Legacy Administration Tests.

Ensures that historical Opportunities models are not
exposed through Django administration while retaining
application, model, database, and migration compatibility.
"""

from django.apps import apps
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.urls import NoReverseMatch, reverse

from opportunities.models import (
    Opportunity,
    Application,
)


User = get_user_model()


class LegacyAdministrationTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.superuser = User.objects.create_superuser(
            username="legacy_admin_verification",
            email="legacy-admin@example.test",
            password="TestOnly-LegacyAdmin-2026!",
            role="administrator",
        )

    # =====================================================
    # 01 | ADMIN MODEL REGISTRATION
    # =====================================================

    def test_opportunity_model_is_not_registered(self):

        self.assertFalse(
            admin.site.is_registered(
                Opportunity
            )
        )

    def test_application_model_is_not_registered(self):

        self.assertFalse(
            admin.site.is_registered(
                Application
            )
        )

    # =====================================================
    # 02 | ADMIN URL REMOVAL
    # =====================================================

    def test_opportunity_admin_changelist_is_unavailable(self):

        with self.assertRaises(NoReverseMatch):

            reverse(
                "admin:opportunities_opportunity_changelist"
            )

    def test_application_admin_changelist_is_unavailable(self):

        with self.assertRaises(NoReverseMatch):

            reverse(
                "admin:opportunities_application_changelist"
            )

    def test_opportunity_admin_add_route_is_unavailable(self):

        with self.assertRaises(NoReverseMatch):

            reverse(
                "admin:opportunities_opportunity_add"
            )

    def test_application_admin_add_route_is_unavailable(self):

        with self.assertRaises(NoReverseMatch):

            reverse(
                "admin:opportunities_application_add"
            )

    # =====================================================
    # 03 | ADMIN INTERFACE
    # =====================================================

    def test_legacy_models_are_absent_from_admin_index(self):

        self.client.force_login(
            self.superuser
        )

        response = self.client.get(
            reverse("admin:index")
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        registered_models = {
            (
                app["app_label"],
                model["object_name"],
            )
            for app in response.context["app_list"]
            for model in app["models"]
        }

        self.assertNotIn(
            ("opportunities", "Opportunity"),
            registered_models,
        )

        self.assertNotIn(
            ("opportunities", "Application"),
            registered_models,
        )

    # =====================================================
    # 04 | APPLICATION COMPATIBILITY
    # =====================================================

    def test_legacy_application_remains_installed(self):

        self.assertTrue(
            apps.is_installed(
                "opportunities"
            )
        )

    def test_opportunity_model_remains_available(self):

        model = apps.get_model(
            "opportunities",
            "Opportunity",
        )

        self.assertIs(
            model,
            Opportunity,
        )

    def test_application_model_remains_available(self):

        model = apps.get_model(
            "opportunities",
            "Application",
        )

        self.assertIs(
            model,
            Application,
        )

    # =====================================================
    # 05 | DATABASE COMPATIBILITY
    # =====================================================

    def test_opportunity_database_table_is_preserved(self):

        table_names = (
            connection.introspection.table_names()
        )

        self.assertIn(
            Opportunity._meta.db_table,
            table_names,
        )

    def test_application_database_table_is_preserved(self):

        table_names = (
            connection.introspection.table_names()
        )

        self.assertIn(
            Application._meta.db_table,
            table_names,
        )

    def test_legacy_models_remain_queryable(self):

        opportunity_count = (
            Opportunity.objects.count()
        )

        application_count = (
            Application.objects.count()
        )

        self.assertGreaterEqual(
            opportunity_count,
            0,
        )

        self.assertGreaterEqual(
            application_count,
            0,
        )

    # =====================================================
    # 06 | ADMINISTRATION REMAINS FUNCTIONAL
    # =====================================================

    def test_django_administration_remains_accessible(self):

        self.client.force_login(
            self.superuser
        )

        response = self.client.get(
            reverse("admin:index")
        )

        self.assertEqual(
            response.status_code,
            200,
        )
