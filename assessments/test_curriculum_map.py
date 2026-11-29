from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import StudentProfile

from .curriculum_map import build_curriculum_map

from .models import (
    AcademicProgram,
    Subject,
    SubjectCompetency,
    SubjectPrerequisite,
    Competency,
    AssessmentSession,
    AssessmentResponse,
)


User = get_user_model()


class CurriculumMapTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.program = AcademicProgram.objects.create(
            code="MAP-TEST",
            name="Curriculum Map Test Program",
        )

        cls.other_program = AcademicProgram.objects.create(
            code="MAP-OTHER",
            name="Other Curriculum Map Program",
        )

        cls.student = User.objects.create_user(
            username="map_student",
            email="map-student@example.test",
            role="student",
        )

        cls.other_student = User.objects.create_user(
            username="map_other_student",
            email="map-other@example.test",
            role="student",
        )

        cls.no_profile = User.objects.create_user(
            username="map_no_profile",
            email="map-no-profile@example.test",
            role="student",
        )

        cls.admin = User.objects.create_user(
            username="map_admin",
            email="map-admin@example.test",
            role="administrator",
        )

        cls.profile = StudentProfile.objects.create(
            user=cls.student,
            program=cls.program,
            year_level=2,
        )

        StudentProfile.objects.create(
            user=cls.other_student,
            program=cls.other_program,
            year_level=1,
        )

        cls.subjects = []

        for year in range(1, 5):

            subject = Subject.objects.create(
                program=cls.program,
                code=f"MAP-{year}01",
                name=f"Academic Subject Year {year}",
                year_level=year,
                semester=1,
                units=3,
            )

            cls.subjects.append(subject)

        cls.first = cls.subjects[0]
        cls.second = cls.subjects[1]
        cls.third = cls.subjects[2]
        cls.fourth = cls.subjects[3]

        cls.unclassified = Subject.objects.create(
            program=cls.program,
            code="MAP-999",
            name="Unclassified Subject",
        )

        cls.legacy = Subject.objects.create(
            program=cls.program,
            code="DB-FND",
            name="Legacy Database Subject",
            year_level=1,
            semester=1,
        )

        cls.other_subject = Subject.objects.create(
            program=cls.other_program,
            code="OTHER-101",
            name="Other Program Subject",
            year_level=1,
            semester=1,
        )

        for source, target in zip(
            cls.subjects,
            cls.subjects[1:],
        ):
            SubjectPrerequisite.objects.create(
                prerequisite=source,
                successor=target,
            )

        SubjectPrerequisite.objects.create(
            prerequisite=cls.legacy,
            successor=cls.second,
        )

        cls.competency = Competency.objects.create(
            code="MAP-COMP-01",
            name="Foundational competency",
            description="Apply foundational academic concepts.",
        )

        cls.mapping = SubjectCompetency.objects.create(
            subject=cls.first,
            competency=cls.competency,
        )

        SubjectCompetency.objects.create(
            subject=cls.fourth,
            competency=cls.competency,
        )

        cls.other_mapping = SubjectCompetency.objects.create(
            subject=cls.other_subject,
            competency=cls.competency,
        )

    def get_map(self):
        return build_curriculum_map(self.student)

    def get_node(self, subject):
        return next(
            node
            for node in self.get_map()["nodes"]
            if node["id"] == str(subject.pk)
        )

    def test_01_map_uses_registered_program(self):
        result = self.get_map()

        self.assertEqual(
            result["program"]["code"],
            self.program.code,
        )

    def test_02_map_contains_all_four_years(self):
        years = {
            node["year"]
            for node in self.get_map()["nodes"]
        }

        self.assertTrue(
            {1, 2, 3, 4}.issubset(years)
        )

    def test_03_unclassified_subject_is_preserved(self):
        node = self.get_node(self.unclassified)

        self.assertEqual(node["year"], 0)

    def test_04_legacy_subject_is_excluded(self):
        codes = {
            node["code"]
            for node in self.get_map()["nodes"]
        }

        self.assertNotIn("DB-FND", codes)

    def test_05_other_program_subjects_are_excluded(self):
        codes = {
            node["code"]
            for node in self.get_map()["nodes"]
        }

        self.assertNotIn(
            self.other_subject.code,
            codes,
        )

        other_map = build_curriculum_map(
            self.other_student
        )

        self.assertEqual(
            other_map["subject_count"],
            1,
        )

    def test_06_prerequisite_edges_are_correct(self):
        result = self.get_map()

        self.assertEqual(
            result["relationship_count"],
            3,
        )

        self.assertIn(
            {
                "source": str(self.first.pk),
                "target": str(self.second.pk),
            },
            result["edges"],
        )

    def test_07_subject_dependencies_are_bidirectional(self):
        node = self.get_node(self.second)

        self.assertIn(
            str(self.first.pk),
            node["prerequisites"],
        )

        self.assertIn(
            str(self.third.pk),
            node["successors"],
        )

    def test_08_subject_competencies_are_included(self):
        node = self.get_node(self.first)

        self.assertEqual(
            node["competency_count"],
            1,
        )

        self.assertEqual(
            node["competencies"][0]["code"],
            self.competency.code,
        )

    def test_09_fourth_year_assessment_is_available(self):
        node = self.get_node(self.fourth)

        self.assertTrue(node["assessable"])

        self.assertEqual(
            node["assessment_url"],
            reverse("assessment_create")
            + f"?subject={self.fourth.pk}",
        )

    def test_10_unconfigured_subject_has_no_assessment_link(self):
        node = self.get_node(self.second)

        self.assertFalse(node["assessable"])
        self.assertEqual(node["assessment_url"], "")

    def test_11_missing_profile_has_empty_map(self):
        result = build_curriculum_map(
            self.no_profile
        )

        self.assertTrue(result["profile_required"])
        self.assertEqual(result["nodes"], [])

    def test_12_assessment_progress_is_private(self):

        other_account = User.objects.create_user(
            username="map_same_program",
            email="map-same@example.test",
            role="student",
        )

        StudentProfile.objects.create(
            user=other_account,
            program=self.program,
            year_level=2,
        )

        assessment = AssessmentSession.objects.create(
            user=other_account,
            completed_at=timezone.now(),
        )

        AssessmentResponse.objects.create(
            assessment=assessment,
            subject_competency=self.mapping,
            self_rating=4,
        )

        self.assertFalse(
            self.get_node(self.first)["assessed"]
        )

        own_assessment = AssessmentSession.objects.create(
            user=self.student,
            completed_at=timezone.now(),
        )

        AssessmentResponse.objects.create(
            assessment=own_assessment,
            subject_competency=self.mapping,
            self_rating=4,
        )

        self.assertTrue(
            self.get_node(self.first)["assessed"]
        )

    def test_13_visualization_available_without_assessment(self):

        self.client.force_login(self.student)

        response = self.client.get(
            reverse("academic_visualization")
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Interactive Academic Map",
        )

        self.assertContains(
            response,
            "pcm-map-data",
        )

        self.assertEqual(
            response.context["curriculum_map"]["subject_count"],
            5,
        )

    def test_14_visualization_access_control(self):

        url = reverse("academic_visualization")

        response = self.client.get(url)

        self.assertEqual(response.status_code, 302)

        self.client.force_login(self.admin)

        response = self.client.get(url)

        self.assertEqual(response.status_code, 403)

        self.client.force_login(self.student)

        response = self.client.post(url)

        self.assertEqual(response.status_code, 405)

    def test_15_map_request_does_not_modify_academic_records(self):

        models = (
            AcademicProgram,
            Subject,
            SubjectPrerequisite,
            SubjectCompetency,
            Competency,
            AssessmentSession,
            AssessmentResponse,
        )

        before = [
            model.objects.count()
            for model in models
        ]

        self.client.force_login(self.student)

        response = self.client.get(
            reverse("academic_pathway")
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Interactive Academic Map",
        )

        after = [
            model.objects.count()
            for model in models
        ]

        self.assertEqual(before, after)
