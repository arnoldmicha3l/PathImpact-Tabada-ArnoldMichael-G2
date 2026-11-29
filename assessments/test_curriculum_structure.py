from django.test import SimpleTestCase

from assessments.curriculum_structure import (
    get_curriculum_summary,
    get_subject_metadata,
    load_bsit_curriculum,
)


class CurriculumStructureTests(SimpleTestCase):

    def setUp(self):

        self.catalog = load_bsit_curriculum()

        self.summary = get_curriculum_summary(
            "BSIT"
        )

    def test_total_catalog_entries(self):

        self.assertEqual(
            len(self.catalog), 78
        )

    def test_required_curriculum_slots(self):

        self.assertEqual(
            self.summary["required_slots"], 54
        )

    def test_elective_alternatives(self):

        self.assertEqual(
            self.summary["elective_alternatives"], 24
        )

    def test_required_curriculum_units(self):

        self.assertEqual(
            self.summary["required_units"], 161
        )

    def test_four_academic_years(self):

        self.assertEqual(
            len(self.summary["years"]), 4
        )

    def test_required_slots_per_year(self):

        self.assertEqual(
            [
                row["required_slots"]
                for row in self.summary["years"]
            ],
            [17, 16, 14, 7],
        )

    def test_elective_alternatives_not_double_counted(self):

        for row in self.catalog.values():

            if row["kind"] == "elective_alternative":

                self.assertFalse(
                    row["counts_toward_curriculum"]
                )

    def test_elective_slots_count_toward_curriculum(self):

        for row in self.catalog.values():

            if row["kind"] == "elective_slot":

                self.assertTrue(
                    row["counts_toward_curriculum"]
                )

    def test_all_alternatives_have_valid_parent(self):

        for row in self.catalog.values():

            if row["kind"] == "elective_alternative":

                self.assertIn(
                    row["group"], self.catalog
                )

                self.assertEqual(
                    self.catalog[row["group"]]["kind"],
                    "elective_slot",
                )

    def test_alternatives_inherit_academic_year(self):

        for row in self.catalog.values():

            if row["kind"] == "elective_alternative":

                parent = self.catalog[row["group"]]

                self.assertEqual(
                    row["year"], parent["year"]
                )

                self.assertEqual(
                    row["semester"],
                    parent["semester"],
                )

    def test_ojt_is_fourth_year(self):

        subject = self.catalog["IT412"]

        self.assertEqual(subject["year"], 4)
        self.assertEqual(subject["semester"], 2)
        self.assertEqual(subject["units"], 12)

    def test_capstone_two_is_fourth_year(self):

        subject = self.catalog["IT411"]

        self.assertEqual(subject["year"], 4)

    def test_information_management_is_required(self):

        subject = self.catalog["CSIT226"]

        self.assertEqual(
            subject["kind"], "required"
        )

        self.assertEqual(subject["year"], 2)

    def test_other_program_is_not_given_bsit_metadata(self):

        self.assertIsNone(
            get_subject_metadata(
                "BSCS", "CSIT226"
            )
        )

        self.assertIsNone(
            get_curriculum_summary("BSCS")
        )

    def test_unknown_subject_returns_none(self):

        self.assertIsNone(
            get_subject_metadata(
                "BSIT", "UNKNOWN"
            )
        )
