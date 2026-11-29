from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from .review_plan import (
    build_review_plan,
    classify_priority,
)


class ReviewPlanTests(SimpleTestCase):

    def setUp(self):

        self.user = SimpleNamespace(
            pk=1,
            is_authenticated=True,
            is_active=True,
            role="student",
        )

        self.program = SimpleNamespace(
            pk=1,
            code="BSIT",
            name="Information Technology",
        )

        self.source = SimpleNamespace(
            pk=10,
            code="CS101",
            name="Programming",
        )

        self.other_source = SimpleNamespace(
            pk=11,
            code="CS102",
            name="Databases",
        )

        self.target = SimpleNamespace(
            pk=20,
            code="CS201",
            name="Application Development",
        )

        self.other_target = SimpleNamespace(
            pk=21,
            code="CS202",
            name="Software Engineering",
        )

        self.competency = SimpleNamespace(
            pk=30,
            code="COMP01",
            name="Programming fundamentals",
            description="Apply programming concepts.",
        )

        self.other_competency = SimpleNamespace(
            pk=31,
            code="COMP02",
            name="Database fundamentals",
            description="Apply database concepts.",
        )

    def recommendation(
        self,
        rating=2,
        relevance=3,
        source=None,
        target=None,
        competency=None,
    ):

        return {
            "source": source or self.source,
            "subject": target or self.target,
            "competency": competency or self.competency,
            "rating": rating,
            "relevance": relevance,
            "priority_score": (
                (5 - rating) * relevance
            ),
            "assessment_id": 100,
        }

    def plan(
        self,
        recommendations=None,
        profile_required=False,
        rated_mapping_count=2,
    ):

        payload = {
            "program": (
                None
                if profile_required
                else self.program
            ),
            "profile_required": profile_required,
            "coverage": 25,
            "rated_mapping_count": rated_mapping_count,
            "recommendations": (
                recommendations or []
            ),
        }

        with patch(
            "assessments.review_plan.build_consolidated_readiness",
            return_value=payload,
        ) as engine:

            result = build_review_plan(
                self.user
            )

            engine.assert_called_once_with(
                self.user
            )

        return result

    def test_01_high_priority_maximum(self):

        self.assertEqual(
            classify_priority(12),
            "high",
        )

    def test_02_high_priority_boundary(self):

        self.assertEqual(
            classify_priority(9),
            "high",
        )

    def test_03_medium_priority_upper_boundary(self):

        self.assertEqual(
            classify_priority(8),
            "medium",
        )

    def test_04_medium_priority_lower_boundary(self):

        self.assertEqual(
            classify_priority(5),
            "medium",
        )

    def test_05_low_priority_boundary(self):

        self.assertEqual(
            classify_priority(4),
            "low",
        )

    def test_06_low_priority_minimum(self):

        self.assertEqual(
            classify_priority(2),
            "low",
        )

    def test_07_empty_plan(self):

        result = self.plan()

        self.assertEqual(
            result["task_count"],
            0,
        )

        self.assertEqual(
            result["tasks"],
            [],
        )

    def test_08_profile_required(self):

        result = self.plan(
            profile_required=True,
        )

        self.assertTrue(
            result["profile_required"]
        )

        self.assertEqual(
            result["tasks"],
            [],
        )

    def test_09_single_gap_creates_one_task(self):

        result = self.plan([
            self.recommendation(),
        ])

        self.assertEqual(
            result["task_count"],
            1,
        )

    def test_10_repeated_gap_is_grouped(self):

        result = self.plan([
            self.recommendation(),
            self.recommendation(
                target=self.other_target,
            ),
        ])

        self.assertEqual(
            result["task_count"],
            1,
        )

        self.assertEqual(
            result["tasks"][0]["target_count"],
            2,
        )

    def test_11_highest_priority_is_preserved(self):

        result = self.plan([
            self.recommendation(
                rating=2,
                relevance=1,
            ),
            self.recommendation(
                rating=2,
                relevance=3,
                target=self.other_target,
            ),
        ])

        self.assertEqual(
            result["tasks"][0]["priority_score"],
            9,
        )

    def test_12_different_source_subjects_are_separate(self):

        result = self.plan([
            self.recommendation(),
            self.recommendation(
                source=self.other_source,
            ),
        ])

        self.assertEqual(
            result["task_count"],
            2,
        )

    def test_13_different_competencies_are_separate(self):

        result = self.plan([
            self.recommendation(),
            self.recommendation(
                competency=self.other_competency,
            ),
        ])

        self.assertEqual(
            result["task_count"],
            2,
        )

    def test_14_tasks_ranked_by_priority(self):

        result = self.plan([
            self.recommendation(
                rating=3,
                relevance=1,
            ),
            self.recommendation(
                rating=1,
                relevance=3,
                competency=self.other_competency,
            ),
        ])

        self.assertEqual(
            result["tasks"][0]["priority_score"],
            12,
        )

        self.assertEqual(
            result["tasks"][0]["rank"],
            1,
        )

    def test_15_high_priority_count(self):

        result = self.plan([
            self.recommendation(
                rating=1,
                relevance=3,
            ),
        ])

        self.assertEqual(
            result["high_count"],
            1,
        )

    def test_16_medium_priority_count(self):

        result = self.plan([
            self.recommendation(
                rating=2,
                relevance=2,
            ),
        ])

        self.assertEqual(
            result["medium_count"],
            1,
        )

    def test_17_low_priority_count(self):

        result = self.plan([
            self.recommendation(
                rating=3,
                relevance=1,
            ),
        ])

        self.assertEqual(
            result["low_count"],
            1,
        )

    def test_18_affected_subjects_are_unique(self):

        result = self.plan([
            self.recommendation(),
            self.recommendation(
                competency=self.other_competency,
            ),
        ])

        self.assertEqual(
            result["affected_count"],
            1,
        )

    def test_19_source_subject_count_is_unique(self):

        result = self.plan([
            self.recommendation(),
            self.recommendation(
                competency=self.other_competency,
            ),
        ])

        self.assertEqual(
            result["source_count"],
            1,
        )

    def test_20_source_groups_are_created(self):

        result = self.plan([
            self.recommendation(),
            self.recommendation(
                competency=self.other_competency,
            ),
        ])

        self.assertEqual(
            len(result["groups"]),
            1,
        )

        self.assertEqual(
            result["groups"][0]["task_count"],
            2,
        )

    def test_21_review_guidance_is_available(self):

        result = self.plan([
            self.recommendation(),
        ])

        self.assertEqual(
            len(result["tasks"][0]["review_steps"]),
            4,
        )

    def test_22_missing_rating_is_not_a_gap(self):

        item = self.recommendation()

        item["rating"] = None

        result = self.plan([item])

        self.assertEqual(
            result["task_count"],
            0,
        )

    def test_23_high_rating_is_not_a_gap(self):

        result = self.plan([
            self.recommendation(
                rating=5,
            ),
        ])

        self.assertEqual(
            result["task_count"],
            0,
        )

    def test_24_invalid_relevance_is_ignored(self):

        result = self.plan([
            self.recommendation(
                relevance=0,
            ),
        ])

        self.assertEqual(
            result["task_count"],
            0,
        )

    def test_25_duplicate_target_is_not_counted_twice(self):

        item = self.recommendation()

        result = self.plan([
            item,
            item,
        ])

        self.assertEqual(
            result["tasks"][0]["target_count"],
            1,
        )
