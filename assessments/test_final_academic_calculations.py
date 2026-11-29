from decimal import Decimal

from django.test import SimpleTestCase

from assessments.consolidated_readiness import (
    calculate_weighted_score,
)


class FinalAcademicCalculationTests(SimpleTestCase):

    def calculate(self, pairs):
        evidence = [
            {
                "rating": rating,
                "relevance": relevance,
            }
            for rating, relevance in pairs
        ]

        return calculate_weighted_score(evidence)

    def test_01_minimum_readiness(self):
        self.assertEqual(
            self.calculate([(1, 1)]),
            Decimal("1.00"),
        )

    def test_02_maximum_readiness(self):
        self.assertEqual(
            self.calculate([(5, 3)]),
            Decimal("5.00"),
        )

    def test_03_equal_weight_average(self):
        self.assertEqual(
            self.calculate([
                (1, 2),
                (5, 2),
            ]),
            Decimal("3.00"),
        )

    def test_04_high_relevance_low_rating(self):
        self.assertEqual(
            self.calculate([
                (1, 3),
                (5, 1),
            ]),
            Decimal("2.00"),
        )

    def test_05_high_relevance_high_rating(self):
        self.assertEqual(
            self.calculate([
                (1, 1),
                (5, 3),
            ]),
            Decimal("4.00"),
        )

    def test_06_three_competency_average(self):
        self.assertEqual(
            self.calculate([
                (2, 1),
                (3, 2),
                (4, 3),
            ]),
            Decimal("3.33"),
        )

    def test_07_missing_rating_blocks_score(self):
        self.assertIsNone(
            self.calculate([
                (5, 3),
                (None, 2),
            ])
        )

    def test_08_empty_evidence_blocks_score(self):
        self.assertIsNone(
            self.calculate([])
        )

    def test_09_order_does_not_change_score(self):
        evidence = [
            (2, 3),
            (5, 1),
            (4, 2),
        ]

        self.assertEqual(
            self.calculate(evidence),
            self.calculate(list(reversed(evidence))),
        )

    def test_10_uniform_rating_ignores_weight_distribution(self):
        self.assertEqual(
            self.calculate([
                (4, 1),
                (4, 2),
                (4, 3),
            ]),
            Decimal("4.00"),
        )

    def test_11_repeated_identical_evidence_same_average(self):
        evidence = [
            (2, 1),
            (5, 3),
        ]

        self.assertEqual(
            self.calculate(evidence),
            self.calculate(evidence * 2),
        )

    def test_12_weighted_score_stays_within_rating_bounds(self):
        for first in range(1, 6):
            for second in range(1, 6):
                for first_weight in range(1, 4):
                    for second_weight in range(1, 4):
                        result = self.calculate([
                            (first, first_weight),
                            (second, second_weight),
                        ])

                        self.assertGreaterEqual(
                            result,
                            Decimal("1.00"),
                        )

                        self.assertLessEqual(
                            result,
                            Decimal("5.00"),
                        )

    def test_13_higher_rating_never_reduces_readiness(self):
        for rating in range(1, 5):
            previous = self.calculate([
                (rating, 3),
                (3, 2),
            ])

            updated = self.calculate([
                (rating + 1, 3),
                (3, 2),
            ])

            self.assertGreaterEqual(
                updated,
                previous,
            )

    def test_14_exact_decimal_precision(self):
        result = self.calculate([
            (1, 1),
            (2, 2),
        ])

        self.assertEqual(
            result,
            Decimal("1.67"),
        )

    def test_15_zero_total_weight_has_no_score(self):
        self.assertIsNone(
            self.calculate([
                (4, 0),
                (5, 0),
            ])
        )
