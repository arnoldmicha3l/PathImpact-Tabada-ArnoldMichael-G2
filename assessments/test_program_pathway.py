
"""
PathImpact - Program-Specific Academic Pathway Tests.

Verifies academic program isolation, curriculum grouping,
profile handling, prerequisite visibility, access control,
and read-only academic workspace behavior.
"""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import StudentProfile

from .models import (
    AcademicProgram,
    Subject,
    SubjectPrerequisite,
    SubjectCompetency,
    Competency,
)


User = get_user_model()


class ProgramPathwayTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        # =================================================
        # 01 | ACADEMIC PROGRAMS
        # =================================================

        cls.program_a = AcademicProgram.objects.create(
            code="TEST-PATH-A",
            name="Test Academic Program A",
        )

        cls.program_b = AcademicProgram.objects.create(
            code="TEST-PATH-B",
            name="Test Academic Program B",
        )

        cls.empty_program = AcademicProgram.objects.create(
            code="TEST-PATH-C",
            name="Test Empty Academic Program",
        )

        # =================================================
        # 02 | STUDENT ACCOUNTS
        # =================================================

        cls.student_a = User.objects.create_user(
            username="pathway_student_a",
            email="pathway-a@example.test",
            role="student",
        )

        cls.student_b = User.objects.create_user(
            username="pathway_student_b",
            email="pathway-b@example.test",
            role="student",
        )

        cls.student_without_profile = User.objects.create_user(
            username="pathway_no_profile",
            email="pathway-no-profile@example.test",
            role="student",
        )

        cls.student_empty_program = User.objects.create_user(
            username="pathway_empty_program",
            email="pathway-empty@example.test",
            role="student",
        )

        cls.administrator = User.objects.create_user(
            username="pathway_administrator",
            email="pathway-admin@example.test",
            role="administrator",
        )

        # =================================================
        # 03 | STUDENT ACADEMIC PROFILES
        # =================================================

        cls.profile_a = StudentProfile.objects.create(
            user=cls.student_a,
            program=cls.program_a,
            year_level=2,
        )

        cls.profile_b = StudentProfile.objects.create(
            user=cls.student_b,
            program=cls.program_b,
            year_level=1,
        )

        cls.empty_profile = StudentProfile.objects.create(
            user=cls.student_empty_program,
            program=cls.empty_program,
            year_level=1,
        )

        # =================================================
        # 04 | PROGRAM A SUBJECTS
        # =================================================

        cls.subject_a1 = Subject.objects.create(
            program=cls.program_a,
            code="PATH-A101",
            name="Program A Computing Fundamentals",
            year_level=1,
            semester=1,
            units=3,
        )

        cls.subject_a2 = Subject.objects.create(
            program=cls.program_a,
            code="PATH-A102",
            name="Program A Programming Fundamentals",
            year_level=1,
            semester=2,
            units=3,
        )

        cls.subject_a3 = Subject.objects.create(
            program=cls.program_a,
            code="PATH-A201",
            name="Program A Advanced Programming",
            year_level=2,
            semester=1,
            units=3,
        )

        cls.subject_a4 = Subject.objects.create(
            program=cls.program_a,
            code="PATH-A301",
            name="Program A Software Engineering",
            year_level=3,
            semester=1,
            units=3,
        )

        cls.unclassified_subject = Subject.objects.create(
            program=cls.program_a,
            code="PATH-A999",
            name="Program A Unclassified Subject",
            year_level=None,
            semester=None,
            units=3,
        )

        cls.legacy_subject = Subject.objects.create(
            program=cls.program_a,
            code="DB-FND",
            name="Legacy Database Foundations",
            year_level=1,
            semester=1,
            units=3,
        )

        # =================================================
        # 05 | PROGRAM B SUBJECTS
        # =================================================

        cls.subject_b1 = Subject.objects.create(
            program=cls.program_b,
            code="PATH-B101",
            name="Program B Information Systems",
            year_level=1,
            semester=1,
            units=3,
        )

        cls.subject_b2 = Subject.objects.create(
            program=cls.program_b,
            code="PATH-B201",
            name="Program B Systems Analysis",
            year_level=2,
            semester=1,
            units=3,
        )

        # =================================================
        # 06 | PREREQUISITE RELATIONSHIPS
        # =================================================

        cls.relationship_a1 = SubjectPrerequisite.objects.create(
            prerequisite=cls.subject_a1,
            successor=cls.subject_a2,
        )

        cls.relationship_a2 = SubjectPrerequisite.objects.create(
            prerequisite=cls.subject_a2,
            successor=cls.subject_a3,
        )

        cls.relationship_a3 = SubjectPrerequisite.objects.create(
            prerequisite=cls.subject_a3,
            successor=cls.subject_a4,
        )

        cls.relationship_b1 = SubjectPrerequisite.objects.create(
            prerequisite=cls.subject_b1,
            successor=cls.subject_b2,
        )

        cls.legacy_relationship = SubjectPrerequisite.objects.create(
            prerequisite=cls.legacy_subject,
            successor=cls.subject_a3,
        )

        # =================================================
        # 07 | COMPETENCY MAPPINGS
        # =================================================

        cls.competency_a = Competency.objects.create(
            code="PATH-TEST-COMP-A",
            name="Program A Competency",
            description="Demonstrate Program A competencies.",
        )

        cls.competency_b = Competency.objects.create(
            code="PATH-TEST-COMP-B",
            name="Program B Competency",
            description="Demonstrate Program B competencies.",
        )

        cls.mapping_a1 = SubjectCompetency.objects.create(
            subject=cls.subject_a1,
            competency=cls.competency_a,
        )

        cls.mapping_a2 = SubjectCompetency.objects.create(
            subject=cls.subject_a2,
            competency=cls.competency_a,
        )

        cls.mapping_b1 = SubjectCompetency.objects.create(
            subject=cls.subject_b1,
            competency=cls.competency_b,
        )

        cls.legacy_mapping = SubjectCompetency.objects.create(
            subject=cls.legacy_subject,
            competency=cls.competency_a,
        )

    def setUp(self):

        self.url = reverse("academic_pathway")

    # =====================================================
    # 08 | PROGRAM ISOLATION
    # =====================================================

    def test_student_uses_registered_academic_program(self):

        self.client.force_login(self.student_a)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["program"],
            self.program_a,
        )

        self.assertEqual(
            response.context["profile"],
            self.profile_a,
        )

        self.assertFalse(
            response.context["profile_required"]
        )

    def test_second_student_uses_different_program(self):

        self.client.force_login(self.student_b)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["program"],
            self.program_b,
        )

    def test_subjects_are_limited_to_registered_program(self):

        self.client.force_login(self.student_a)

        response = self.client.get(self.url)

        actual_ids = {
            subject.pk
            for subject in response.context["subjects"]
        }

        expected_ids = {
            self.subject_a1.pk,
            self.subject_a2.pk,
            self.subject_a3.pk,
            self.subject_a4.pk,
            self.unclassified_subject.pk,
        }

        self.assertEqual(actual_ids, expected_ids)

    def test_other_program_subjects_are_excluded(self):

        self.client.force_login(self.student_a)

        response = self.client.get(self.url)

        subject_ids = {
            subject.pk
            for subject in response.context["subjects"]
        }

        self.assertNotIn(
            self.subject_b1.pk,
            subject_ids,
        )

        self.assertNotIn(
            self.subject_b2.pk,
            subject_ids,
        )

    def test_program_query_parameter_cannot_override_profile(self):

        self.client.force_login(self.student_a)

        response = self.client.get(
            self.url,
            {
                "program": self.program_b.pk,
                "program_id": self.program_b.pk,
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["program"],
            self.program_a,
        )

    def test_updated_profile_program_changes_pathway(self):

        StudentProfile.objects.filter(
            pk=self.profile_a.pk
        ).update(
            program=self.program_b,
        )

        self.client.force_login(self.student_a)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["program"],
            self.program_b,
        )

        self.assertEqual(
            response.context["subject_count"],
            2,
        )

    # =====================================================
    # 09 | SUBJECT GROUPING
    # =====================================================

    def test_subject_count_excludes_legacy_subject(self):

        self.client.force_login(self.student_a)

        response = self.client.get(self.url)

        self.assertEqual(
            response.context["subject_count"],
            5,
        )

    def test_subjects_are_grouped_by_year_level(self):

        self.client.force_login(self.student_a)

        response = self.client.get(self.url)

        groups = {
            group["year"]: {
                subject.pk
                for subject in group["subjects"]
            }
            for group in response.context["year_groups"]
        }

        self.assertEqual(
            groups,
            {
                1: {
                    self.subject_a1.pk,
                    self.subject_a2.pk,
                },
                2: {
                    self.subject_a3.pk,
                },
                3: {
                    self.subject_a4.pk,
                },
            },
        )

    def test_year_groups_follow_academic_order(self):

        self.client.force_login(self.student_a)

        response = self.client.get(self.url)

        years = [
            group["year"]
            for group in response.context["year_groups"]
        ]

        self.assertEqual(
            years,
            [1, 2, 3],
        )

    def test_unclassified_subjects_are_preserved(self):

        self.client.force_login(self.student_a)

        response = self.client.get(self.url)

        unclassified_ids = {
            subject.pk
            for subject in response.context[
                "unclassified_subjects"
            ]
        }

        self.assertEqual(
            unclassified_ids,
            {self.unclassified_subject.pk},
        )

    def test_legacy_subject_is_excluded_from_all_groups(self):

        self.client.force_login(self.student_a)

        response = self.client.get(self.url)

        grouped_ids = {
            subject.pk
            for group in response.context["year_groups"]
            for subject in group["subjects"]
        }

        self.assertNotIn(
            self.legacy_subject.pk,
            grouped_ids,
        )

    # =====================================================
    # 10 | PREREQUISITE RELATIONSHIPS
    # =====================================================

    def test_prerequisites_belong_to_registered_program(self):

        self.client.force_login(self.student_a)

        response = self.client.get(self.url)

        relationships = list(
            response.context["relationships"]
        )

        self.assertEqual(
            len(relationships),
            3,
        )

        for relationship in relationships:

            self.assertEqual(
                relationship.prerequisite.program_id,
                self.program_a.pk,
            )

            self.assertEqual(
                relationship.successor.program_id,
                self.program_a.pk,
            )

    def test_other_program_relationships_are_excluded(self):

        self.client.force_login(self.student_a)

        response = self.client.get(self.url)

        relationship_ids = {
            relationship.pk
            for relationship in response.context[
                "relationships"
            ]
        }

        self.assertNotIn(
            self.relationship_b1.pk,
            relationship_ids,
        )

    def test_legacy_relationship_is_excluded(self):

        self.client.force_login(self.student_a)

        response = self.client.get(self.url)

        relationship_ids = {
            relationship.pk
            for relationship in response.context[
                "relationships"
            ]
        }

        self.assertNotIn(
            self.legacy_relationship.pk,
            relationship_ids,
        )

    def test_relationship_count_matches_visible_relationships(self):

        self.client.force_login(self.student_a)

        response = self.client.get(self.url)

        self.assertEqual(
            response.context["relationship_count"],
            len(
                list(
                    response.context["relationships"]
                )
            ),
        )

    # =====================================================
    # 11 | COMPETENCY MAPPING COUNTS
    # =====================================================

    def test_mapping_count_excludes_other_programs_and_legacy(self):

        self.client.force_login(self.student_a)

        response = self.client.get(self.url)

        self.assertEqual(
            response.context["mapping_count"],
            2,
        )

    def test_second_program_has_independent_mapping_count(self):

        self.client.force_login(self.student_b)

        response = self.client.get(self.url)

        self.assertEqual(
            response.context["mapping_count"],
            1,
        )

    # =====================================================
    # 12 | MISSING ACADEMIC PROFILE
    # =====================================================

    def test_missing_profile_does_not_display_default_program(self):

        self.client.force_login(
            self.student_without_profile
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertIsNone(
            response.context["program"]
        )

        self.assertIsNone(
            response.context["profile"]
        )

        self.assertTrue(
            response.context["profile_required"]
        )

    def test_missing_profile_has_empty_curriculum(self):

        self.client.force_login(
            self.student_without_profile
        )

        response = self.client.get(self.url)

        self.assertEqual(
            list(response.context["subjects"]),
            [],
        )

        self.assertEqual(
            response.context["subject_count"],
            0,
        )

        self.assertEqual(
            response.context["relationship_count"],
            0,
        )

        self.assertEqual(
            response.context["mapping_count"],
            0,
        )

        self.assertEqual(
            response.context["year_groups"],
            [],
        )

        self.assertEqual(
            list(
                response.context["unclassified_subjects"]
            ),
            [],
        )

    def test_missing_profile_request_does_not_create_profile(self):

        self.client.force_login(
            self.student_without_profile
        )

        self.client.get(self.url)

        self.assertFalse(
            StudentProfile.objects.filter(
                user=self.student_without_profile,
            ).exists()
        )

    # =====================================================
    # 13 | EMPTY ACADEMIC PROGRAM
    # =====================================================

    def test_empty_program_remains_selected(self):

        self.client.force_login(
            self.student_empty_program
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["program"],
            self.empty_program,
        )

        self.assertFalse(
            response.context["profile_required"]
        )

    def test_empty_program_has_zero_academic_records(self):

        self.client.force_login(
            self.student_empty_program
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.context["subject_count"],
            0,
        )

        self.assertEqual(
            response.context["relationship_count"],
            0,
        )

        self.assertEqual(
            response.context["mapping_count"],
            0,
        )

        self.assertEqual(
            response.context["year_groups"],
            [],
        )

    # =====================================================
    # 14 | ACCESS CONTROL
    # =====================================================

    def test_guest_cannot_access_academic_pathway(self):

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            302,
        )

    def test_administrator_cannot_access_student_pathway(self):

        self.client.force_login(
            self.administrator
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            403,
        )

    def test_student_pathway_rejects_post_requests(self):

        self.client.force_login(self.student_a)

        response = self.client.post(
            self.url,
            {
                "program": self.program_b.pk,
            },
        )

        self.assertEqual(
            response.status_code,
            405,
        )

        self.profile_a.refresh_from_db()

        self.assertEqual(
            self.profile_a.program_id,
            self.program_a.pk,
        )

    def test_student_pathway_supports_head_requests(self):

        self.client.force_login(self.student_a)

        response = self.client.head(self.url)

        self.assertEqual(
            response.status_code,
            200,
        )

    # =====================================================
    # 15 | DATABASE INTEGRITY
    # =====================================================

    def test_pathway_request_does_not_modify_academic_records(self):

        self.client.force_login(self.student_a)

        before = {
            "programs": AcademicProgram.objects.count(),
            "subjects": Subject.objects.count(),
            "relationships": SubjectPrerequisite.objects.count(),
            "competencies": Competency.objects.count(),
            "mappings": SubjectCompetency.objects.count(),
            "profiles": StudentProfile.objects.count(),
        }

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            200,
        )

        after = {
            "programs": AcademicProgram.objects.count(),
            "subjects": Subject.objects.count(),
            "relationships": SubjectPrerequisite.objects.count(),
            "competencies": Competency.objects.count(),
            "mappings": SubjectCompetency.objects.count(),
            "profiles": StudentProfile.objects.count(),
        }

        self.assertEqual(
            before,
            after,
        )

    def test_legacy_subject_remains_in_database(self):

        self.client.force_login(self.student_a)

        self.client.get(self.url)

        self.assertTrue(
            Subject.objects.filter(
                pk=self.legacy_subject.pk,
            ).exists()
        )

        self.assertTrue(
            SubjectPrerequisite.objects.filter(
                pk=self.legacy_relationship.pk,
            ).exists()
        )

        self.assertTrue(
            SubjectCompetency.objects.filter(
                pk=self.legacy_mapping.pk,
            ).exists()
        )

    # =====================================================
    # 16 | CACHE PROTECTION
    # =====================================================

    def test_student_pathway_is_not_publicly_cached(self):

        self.client.force_login(self.student_a)

        response = self.client.get(self.url)

        cache_control = response.headers.get(
            "Cache-Control",
            "",
        )

        self.assertIn(
            "no-store",
            cache_control,
        )

        self.assertIn(
            "private",
            cache_control,
        )
