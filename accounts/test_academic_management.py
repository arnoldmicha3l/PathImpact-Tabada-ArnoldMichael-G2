from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from assessments.models import (
    AcademicProgram,
    Subject,
    Competency,
    SubjectCompetency,
    SubjectPrerequisite,
    CompetencyImpact,
)

from .academic_management import (
    build_academic_management,
    percentage,
)

from .academic_management_views import (
    safe_csv,
)


class AcademicManagementUtilityTests(SimpleTestCase):

    def test_01_zero_denominator(self):

        self.assertEqual(
            percentage(0, 0),
            0,
        )

    def test_02_complete_coverage(self):

        self.assertEqual(
            percentage(5, 5),
            100,
        )

    def test_03_partial_coverage(self):

        self.assertEqual(
            percentage(1, 3),
            33.3,
        )

    def test_04_csv_equals_formula(self):

        self.assertEqual(
            safe_csv("=1+1"),
            "'=1+1",
        )

    def test_05_csv_plus_formula(self):

        self.assertEqual(
            safe_csv("+1+1"),
            "'+1+1",
        )

    def test_06_csv_minus_formula(self):

        self.assertEqual(
            safe_csv("-1+1"),
            "'-1+1",
        )

    def test_07_csv_at_formula(self):

        self.assertEqual(
            safe_csv("@SUM(A1:A2)"),
            "'@SUM(A1:A2)",
        )

    def test_08_csv_normal_text(self):

        self.assertEqual(
            safe_csv("BSIT"),
            "BSIT",
        )


class AcademicManagementCatalogTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.program = AcademicProgram.objects.create(
            code="PAM-TEST",
            name="Academic Management Test Program",
        )

        cls.other_program = AcademicProgram.objects.create(
            code="PAM-OTHER",
            name="Other Academic Management Program",
        )

        cls.empty_program = AcademicProgram.objects.create(
            code="PAM-EMPTY",
            name="Empty Academic Management Program",
        )

        cls.source = Subject.objects.create(
            program=cls.program,
            code="PAM101",
            name="Programming Fundamentals",
            year_level=1,
            semester=1,
            units=3,
        )

        cls.target = Subject.objects.create(
            program=cls.program,
            code="PAM201",
            name="Application Development",
            year_level=2,
            semester=1,
            units=3,
        )

        cls.unclassified = Subject.objects.create(
            program=cls.program,
            code="PAM301",
            name="Unclassified Subject",
            year_level=None,
            semester=None,
            units=3,
        )

        cls.legacy = Subject.objects.create(
            program=cls.program,
            code="DB-FND",
            name="Legacy Database Subject",
            year_level=1,
            semester=1,
            units=3,
        )

        cls.other_subject = Subject.objects.create(
            program=cls.other_program,
            code="PAM401",
            name="Other Program Subject",
            year_level=4,
            semester=1,
            units=3,
        )

        cls.competency = Competency.objects.create(
            code="PAM-COMP-01",
            name="Programming Concepts",
            description="Apply programming fundamentals.",
        )

        cls.mapping = SubjectCompetency.objects.create(
            subject=cls.source,
            competency=cls.competency,
        )

        cls.relationship = SubjectPrerequisite.objects.create(
            prerequisite=cls.source,
            successor=cls.target,
        )

    def row(self, program=None):

        catalog = build_academic_management()

        program = program or self.program

        return next(
            row
            for row in catalog["programs"]
            if row["program"].pk == program.pk
        )

    def test_09_program_subject_count(self):

        self.assertEqual(
            self.row()["subject_count"],
            3,
        )

    def test_10_legacy_subject_excluded(self):

        catalog = build_academic_management()

        self.assertFalse(
            any(
                issue["code"] == "DB-FND"
                for issue in catalog["issues"]
            )
        )

    def test_11_mapped_subject_count(self):

        self.assertEqual(
            self.row()["mapped_count"],
            1,
        )

    def test_12_unmapped_subject_count(self):

        self.assertEqual(
            self.row()["unmapped_count"],
            2,
        )

    def test_13_mapping_coverage(self):

        self.assertEqual(
            self.row()["mapping_coverage"],
            33.3,
        )

    def test_14_other_program_isolated(self):

        self.assertEqual(
            self.row(
                self.other_program
            )["subject_count"],
            1,
        )

    def test_15_empty_program_status(self):

        self.assertEqual(
            self.row(
                self.empty_program
            )["status"],
            "empty",
        )

    def test_16_unclassified_subject_count(self):

        self.assertEqual(
            self.row()["unclassified_count"],
            1,
        )

    def test_17_relationship_count(self):

        self.assertEqual(
            self.row()["relationship_count"],
            1,
        )

    def test_18_missing_impact_detected(self):

        catalog = build_academic_management()

        self.assertTrue(
            any(
                issue["program_id"] == self.program.pk
                and issue["title"] == "No valid competency impacts"
                for issue in catalog["issues"]
            )
        )

    def test_19_valid_impact_count(self):

        CompetencyImpact.objects.create(
            prerequisite=self.relationship,
            subject_competency=self.mapping,
            relevance=3,
        )

        self.assertEqual(
            self.row()["valid_impact_count"],
            1,
        )

    def test_20_configured_relationship_count(self):

        CompetencyImpact.objects.create(
            prerequisite=self.relationship,
            subject_competency=self.mapping,
            relevance=2,
        )

        self.assertEqual(
            self.row()["configured_relationship_count"],
            1,
        )

    def test_21_impact_coverage(self):

        CompetencyImpact.objects.create(
            prerequisite=self.relationship,
            subject_competency=self.mapping,
            relevance=2,
        )

        self.assertEqual(
            self.row()["impact_coverage"],
            100,
        )

    def test_22_year_groups(self):

        years = self.row()["years"]

        self.assertEqual(
            [year["year"] for year in years],
            [1, 2, 3, 4],
        )

        self.assertEqual(
            years[0]["mapped_count"],
            1,
        )

    def test_23_catalog_is_read_only(self):

        models = (
            AcademicProgram,
            Subject,
            Competency,
            SubjectCompetency,
            SubjectPrerequisite,
            CompetencyImpact,
        )

        before = [
            model.objects.count()
            for model in models
        ]

        build_academic_management()

        after = [
            model.objects.count()
            for model in models
        ]

        self.assertEqual(
            before,
            after,
        )


class AcademicManagementWorkspaceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        User = get_user_model()

        cls.administrator = User.objects.create_user(
            username="pam_admin",
            email="pam-admin@example.test",
            password="TestPassword123!",
            role=User.Role.ADMINISTRATOR,
        )

        cls.student = User.objects.create_user(
            username="pam_student",
            email="pam-student@example.test",
            password="TestPassword123!",
            role=User.Role.STUDENT,
        )

        cls.program = AcademicProgram.objects.create(
            code="PAM-WEB",
            name="Academic Management Web Program",
        )

        cls.other_program = AcademicProgram.objects.create(
            code="PAM-ALT",
            name="Alternative Academic Management Program",
        )

        Subject.objects.create(
            program=cls.program,
            code="PAM-W101",
            name="Web Test Subject",
            year_level=1,
            semester=1,
            units=3,
        )

    def url(self):

        return reverse(
            "accounts:academic_management"
        )

    def export_url(self):

        return reverse(
            "accounts:academic_management_export"
        )

    def test_24_anonymous_access_rejected(self):

        response = self.client.get(
            self.url()
        )

        self.assertEqual(
            response.status_code,
            302,
        )

    def test_25_student_access_rejected(self):

        self.client.force_login(
            self.student
        )

        response = self.client.get(
            self.url()
        )

        self.assertIn(
            response.status_code,
            (302, 403),
        )

    def test_26_administrator_access(self):

        self.client.force_login(
            self.administrator
        )

        response = self.client.get(
            self.url()
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertContains(
            response,
            "Academic Management",
        )

    def test_27_post_rejected(self):

        self.client.force_login(
            self.administrator
        )

        response = self.client.post(
            self.url()
        )

        self.assertEqual(
            response.status_code,
            405,
        )

    def test_28_program_filter(self):

        self.client.force_login(
            self.administrator
        )

        response = self.client.get(
            self.url(),
            {
                "program": self.program.pk,
            },
        )

        rows = response.context["rows"]

        self.assertEqual(
            len(rows),
            1,
        )

        self.assertEqual(
            rows[0]["program"],
            self.program,
        )

    def test_29_program_search(self):

        self.client.force_login(
            self.administrator
        )

        response = self.client.get(
            self.url(),
            {
                "q": "PAM-WEB",
            },
        )

        self.assertEqual(
            len(response.context["rows"]),
            1,
        )

    def test_30_issue_category_filter(self):

        self.client.force_login(
            self.administrator
        )

        response = self.client.get(
            self.url(),
            {
                "program": self.program.pk,
                "category": "mapping",
            },
        )

        issues = response.context["issues"]

        self.assertTrue(issues)

        self.assertTrue(
            all(
                issue["category"] == "mapping"
                for issue in issues
            )
        )

    def test_31_export_requires_authentication(self):

        response = self.client.get(
            self.export_url()
        )

        self.assertEqual(
            response.status_code,
            302,
        )

    def test_32_student_export_rejected(self):

        self.client.force_login(
            self.student
        )

        response = self.client.get(
            self.export_url()
        )

        self.assertIn(
            response.status_code,
            (302, 403),
        )

    def test_33_administrator_csv_export(self):

        self.client.force_login(
            self.administrator
        )

        response = self.client.get(
            self.export_url()
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertIn(
            "text/csv",
            response["Content-Type"],
        )

        self.assertIn(
            "attachment",
            response["Content-Disposition"],
        )

        self.assertIn(
            "PAM-WEB",
            response.content.decode("utf-8-sig"),
        )

    def test_34_filtered_export(self):

        self.client.force_login(
            self.administrator
        )

        response = self.client.get(
            self.export_url(),
            {
                "program": self.program.pk,
            },
        )

        content = response.content.decode(
            "utf-8-sig"
        )

        self.assertIn(
            "PAM-WEB",
            content,
        )

        self.assertNotIn(
            "PAM-ALT",
            content,
        )

    def test_35_dashboard_management_shortcut(self):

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

        self.assertContains(
            response,
            "Open Academic Management",
        )
