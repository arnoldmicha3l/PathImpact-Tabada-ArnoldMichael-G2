from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles import finders
from django.template.loader import get_template
from django.test import SimpleTestCase
from django.urls import reverse


class ResponsiveAccessibilityTests(SimpleTestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.root = Path(settings.BASE_DIR)

        cls.css_path = (
            cls.root
            / "accounts"
            / "static"
            / "accounts"
            / "responsive_accessibility.css"
        )

        cls.js_path = (
            cls.root
            / "accounts"
            / "static"
            / "accounts"
            / "responsive_accessibility.js"
        )

        cls.base_path = (
            cls.root
            / "accounts"
            / "templates"
            / "accounts"
            / "base.html"
        )

        cls.auth_path = (
            cls.root
            / "accounts"
            / "templates"
            / "accounts"
            / "auth_base.html"
        )

        cls.css = cls.css_path.read_text(
            encoding="utf-8-sig"
        )

        cls.js = cls.js_path.read_text(
            encoding="utf-8-sig"
        )

        cls.base = cls.base_path.read_text(
            encoding="utf-8-sig"
        )

        cls.auth = cls.auth_path.read_text(
            encoding="utf-8-sig"
        )

    def test_01_stylesheet_exists(self):
        self.assertTrue(
            self.css_path.is_file()
        )

    def test_02_javascript_exists(self):
        self.assertTrue(
            self.js_path.is_file()
        )

    def test_03_stylesheet_discoverable(self):
        self.assertIsNotNone(
            finders.find(
                "accounts/responsive_accessibility.css"
            )
        )

    def test_04_javascript_discoverable(self):
        self.assertIsNotNone(
            finders.find(
                "accounts/responsive_accessibility.js"
            )
        )

    def test_05_workspace_stylesheet_integration(self):
        self.assertIn(
            "accounts/responsive_accessibility.css",
            self.base,
        )

    def test_06_workspace_javascript_integration(self):
        self.assertIn(
            "accounts/responsive_accessibility.js",
            self.base,
        )

    def test_07_auth_stylesheet_integration(self):
        self.assertIn(
            "accounts/responsive_accessibility.css",
            self.auth,
        )

    def test_08_auth_javascript_integration(self):
        self.assertIn(
            "accounts/responsive_accessibility.js",
            self.auth,
        )

    def test_09_workspace_template_compiles(self):
        self.assertIsNotNone(
            get_template("accounts/base.html")
        )

    def test_10_auth_template_compiles(self):
        self.assertIsNotNone(
            get_template("accounts/auth_base.html")
        )

    def test_11_mobile_breakpoint_defined(self):
        self.assertIn(
            "max-width: 800px",
            self.css,
        )

    def test_12_tablet_breakpoint_defined(self):
        self.assertIn(
            "max-width: 1100px",
            self.css,
        )

    def test_13_small_screen_breakpoint_defined(self):
        self.assertIn(
            "max-width: 420px",
            self.css,
        )

    def test_14_keyboard_focus_styles_defined(self):
        self.assertIn(
            ":focus-visible",
            self.css,
        )

        self.assertIn(
            "outline-offset",
            self.css,
        )

    def test_15_skip_navigation_defined(self):
        self.assertIn(
            "pa-skip-link",
            self.css,
        )

        self.assertIn(
            "initializeSkipNavigation",
            self.js,
        )

    def test_16_reduced_motion_supported(self):
        self.assertIn(
            "prefers-reduced-motion: reduce",
            self.css,
        )

    def test_17_forced_colors_supported(self):
        self.assertIn(
            "forced-colors: active",
            self.css,
        )

    def test_18_scrollable_tables_supported(self):
        self.assertIn(
            ".pa-table-scroll",
            self.css,
        )

        self.assertIn(
            "overflow-x: auto",
            self.css,
        )

    def test_19_table_keyboard_access_supported(self):
        self.assertIn(
            'setAttribute("tabindex", "0")',
            self.js,
        )

    def test_20_navigation_accessibility_supported(self):
        self.assertIn(
            "aria-expanded",
            self.js,
        )

        self.assertIn(
            "sidebar.inert",
            self.js,
        )

    def test_21_current_navigation_page_supported(self):
        self.assertIn(
            "aria-current",
            self.js,
        )

    def test_22_dialog_accessibility_supported(self):
        self.assertIn(
            "initializeDialogs",
            self.js,
        )

        self.assertIn(
            "aria-labelledby",
            self.js,
        )

    def test_23_workspace_assets_not_duplicated(self):
        self.assertEqual(
            self.base.count(
                "accounts/responsive_accessibility.css"
            ),
            1,
        )

        self.assertEqual(
            self.base.count(
                "accounts/responsive_accessibility.js"
            ),
            1,
        )

    def test_24_auth_assets_not_duplicated(self):
        self.assertEqual(
            self.auth.count(
                "accounts/responsive_accessibility.css"
            ),
            1,
        )

        self.assertEqual(
            self.auth.count(
                "accounts/responsive_accessibility.js"
            ),
            1,
        )

    def test_25_notification_and_assessment_routes_preserved(self):
        routes = [
            "accounts:student_dashboard",
            "accounts:notifications",
            "academic_pathway",
            "assessment_create",
            "readiness_results",
            "review_recommendations",
        ]

        for route in routes:
            with self.subTest(route=route):
                self.assertTrue(
                    reverse(route).startswith("/")
                )
