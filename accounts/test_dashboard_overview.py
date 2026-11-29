from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from .dashboard_overview import (
    calculate_percentage,
    build_year_progress,
    build_dashboard_overview,
)


class DashboardPercentageTests(SimpleTestCase):

    def test_01_zero_total(self):

        self.assertEqual(
            calculate_percentage(0, 0),
            0,
        )

    def test_02_partial_percentage(self):

        self.assertEqual(
            calculate_percentage(2, 5),
            40,
        )

    def test_03_complete_percentage(self):

        self.assertEqual(
            calculate_percentage(5, 5),
            100,
        )

    def test_04_percentage_capped_at_100(self):

        self.assertEqual(
            calculate_percentage(8, 5),
            100,
        )

    def test_05_percentage_not_negative(self):

        self.assertEqual(
            calculate_percentage(-1, 5),
            0,
        )

    def test_06_percentage_rounding(self):

        self.assertEqual(
            calculate_percentage(1, 3),
            33.3,
        )


class DashboardYearProgressTests(SimpleTestCase):

    def item(
        self,
        year,
        rated,
        required,
    ):

        return {
            "subject": SimpleNamespace(
                year_level=year,
            ),
            "rated": rated,
            "required": required,
        }

    def test_07_four_year_groups_always_available(self):

        result = build_year_progress([])

        self.assertEqual(
            [item["year"] for item in result],
            [1, 2, 3, 4],
        )

    def test_08_subjects_grouped_by_year(self):

        result = build_year_progress([
            self.item(1, 2, 5),
            self.item(1, 1, 5),
            self.item(2, 0, 5),
        ])

        self.assertEqual(
            result[0]["subject_count"],
            2,
        )

        self.assertEqual(
            result[1]["subject_count"],
            1,
        )

    def test_09_assessed_subject_count(self):

        result = build_year_progress([
            self.item(1, 2, 5),
            self.item(1, 0, 5),
        ])

        self.assertEqual(
            result[0]["assessed_count"],
            1,
        )

    def test_10_complete_subject_count(self):

        result = build_year_progress([
            self.item(1, 5, 5),
            self.item(1, 2, 5),
        ])

        self.assertEqual(
            result[0]["complete_count"],
            1,
        )

    def test_11_unconfigured_subject_not_complete(self):

        result = build_year_progress([
            self.item(1, 0, 0),
        ])

        self.assertEqual(
            result[0]["complete_count"],
            0,
        )

    def test_12_weighted_mapping_coverage(self):

        result = build_year_progress([
            self.item(1, 2, 2),
            self.item(1, 2, 8),
        ])

        self.assertEqual(
            result[0]["coverage"],
            40,
        )

    def test_13_fourth_year_supported(self):

        result = build_year_progress([
            self.item(4, 3, 5),
        ])

        self.assertEqual(
            result[3]["coverage"],
            60,
        )

    def test_14_unclassified_subjects_supported(self):

        result = build_year_progress([
            self.item(None, 2, 5),
        ])

        self.assertEqual(
            result[-1]["label"],
            "Unclassified",
        )

        self.assertEqual(
            result[-1]["coverage"],
            40,
        )


class DashboardAccessServiceTests(SimpleTestCase):

    def test_15_anonymous_user_has_no_dashboard_data(self):

        user = SimpleNamespace(
            is_authenticated=False,
        )

        result = build_dashboard_overview(user)

        self.assertTrue(
            result["profile_required"]
        )

        self.assertEqual(
            result["recent_assessments"],
            [],
        )

    def test_16_inactive_user_has_no_dashboard_data(self):

        user = SimpleNamespace(
            is_authenticated=True,
            is_active=False,
            role="student",
        )

        result = build_dashboard_overview(user)

        self.assertEqual(
            result["subject_count"],
            0,
        )

    def test_17_administrator_has_no_student_data(self):

        user = SimpleNamespace(
            is_authenticated=True,
            is_active=True,
            role="administrator",
        )

        result = build_dashboard_overview(user)

        self.assertEqual(
            result["review_tasks"],
            [],
        )

    def test_18_missing_profile_has_profile_next_action(self):

        user = SimpleNamespace(
            is_authenticated=True,
            is_active=True,
            role="student",
        )

        with patch(
            "accounts.dashboard_overview.build_consolidated_readiness",
            return_value={
                "profile_required": True,
            },
        ):

            result = build_dashboard_overview(
                user
            )

        self.assertEqual(
            result["next_action"],
            "profile",
        )

    def test_19_missing_profile_has_no_review_tasks(self):

        user = SimpleNamespace(
            is_authenticated=True,
            is_active=True,
            role="student",
        )

        with patch(
            "accounts.dashboard_overview.build_consolidated_readiness",
            return_value={
                "profile_required": True,
            },
        ):

            result = build_dashboard_overview(
                user
            )

        self.assertEqual(
            result["review_count"],
            0,
        )

    def test_20_missing_profile_does_not_call_review_service(self):

        user = SimpleNamespace(
            is_authenticated=True,
            is_active=True,
            role="student",
        )

        with patch(
            "accounts.dashboard_overview.build_consolidated_readiness",
            return_value={
                "profile_required": True,
            },
        ), patch(
            "accounts.dashboard_overview.build_review_plan",
        ) as review:

            build_dashboard_overview(user)

            review.assert_not_called()
