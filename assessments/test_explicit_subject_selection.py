from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import StudentProfile

from .models import (
    AcademicProgram,
    AssessmentSession,
    AssessmentResponse,
    Subject,
    SubjectCompetency,
)

from .eligibility import (
    available_subjects,
    get_assessment_eligibility,
    get_assessment_catalog,
)


class ExplicitSubjectSelectionTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        call_command(
            "load_academic_catalog",
            apply=True,
            stdout=StringIO(),
        )

        call_command(
            "load_competency_catalog",
            apply=True,
            stdout=StringIO(),
        )

        cls.program = AcademicProgram.objects.get(
            code="BSIT"
        )

        cls.subject = Subject.objects.get(
            program=cls.program,
            code="CSIT226",
        )

        cls.student = get_user_model().objects.create_user(
            username="explicit_subject_student",
            email="explicit-subject@example.test",
            role="student",
        )

        cls.profile = StudentProfile.objects.create(
            user=cls.student,
            program=cls.program,
            year_level=3,
        )

        cls.mappings = list(
            SubjectCompetency.objects.filter(
                subject=cls.subject
            )
        )

        cls.ratings = {
            f"rating_{mapping.pk}": "3"
            for mapping in cls.mappings
        }

        cls.url = reverse("assessment_create")

    def setUp(self):

        self.client.force_login(self.student)

    def test_selector_is_displayed_before_assessment(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            "assessments/select_subject.html",
        )

        self.assertContains(response, "CSIT226")

    def test_selected_subject_displays_correct_catalog(self):

        response = self.client.get(
            self.url,
            {"subject": self.subject.pk},
        )

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            "assessments/form.html",
        )

        self.assertEqual(
            response.context["competency_count"],
            8,
        )

        self.assertContains(
            response,
            'name="subject"',
        )

    def test_missing_subject_rejected(self):

        response = self.client.post(
            self.url,
            self.ratings,
        )

        self.assertEqual(response.status_code, 400)

        self.assertFalse(
            AssessmentSession.objects.exists()
        )

    def test_invalid_subject_identifier_rejected(self):

        response = self.client.get(
            self.url,
            {"subject": "invalid"},
        )

        self.assertEqual(response.status_code, 404)

    def test_duplicate_subject_rejected(self):

        response = self.client.post(
            self.url,
            {
                **self.ratings,
                "subject": [
                    self.subject.pk,
                    self.subject.pk,
                ],
            },
        )

        self.assertEqual(response.status_code, 404)

        self.assertFalse(
            AssessmentSession.objects.exists()
        )

    def test_unconfigured_subject_rejected(self):

        subject = Subject.objects.create(
            program=self.program,
            code="UNCONFIGURED-TEST",
            name="Unconfigured Test Subject",
        )

        response = self.client.post(
            self.url,
            {
                **self.ratings,
                "subject": subject.pk,
            },
        )

        self.assertEqual(response.status_code, 403)

        self.assertFalse(
            AssessmentSession.objects.exists()
        )

    def test_cross_program_subject_rejected(self):

        other_program = AcademicProgram.objects.create(
            code="OTHER-TEST",
            name="Other Test Program",
        )

        other_subject = Subject.objects.create(
            program=other_program,
            code="OTHER-101",
            name="Other Program Subject",
        )

        SubjectCompetency.objects.create(
            subject=other_subject,
            competency=self.mappings[0].competency,
        )

        response = self.client.post(
            self.url,
            {
                **self.ratings,
                "subject": other_subject.pk,
            },
        )

        self.assertEqual(response.status_code, 403)

        self.assertFalse(
            AssessmentSession.objects.exists()
        )

    def test_available_subjects_are_program_specific(self):

        for subject in available_subjects(self.profile):

            self.assertEqual(
                subject.program_id,
                self.program.pk,
            )

    def test_selected_catalog_is_subject_specific(self):

        eligibility = get_assessment_eligibility(
            self.student,
            self.subject.pk,
        )

        self.assertTrue(eligibility.allowed)

        catalog = list(
            get_assessment_catalog(eligibility)
        )

        self.assertEqual(len(catalog), 8)

        for mapping in catalog:

            self.assertEqual(
                mapping.subject_id,
                self.subject.pk,
            )

    def test_valid_selected_subject_creates_assessment(self):

        response = self.client.post(
            self.url,
            {
                **self.ratings,
                "subject": self.subject.pk,
            },
        )

        self.assertEqual(response.status_code, 302)

        attempt = AssessmentSession.objects.get(
            user=self.student
        )

        self.assertEqual(
            attempt.responses.count(),
            8,
        )

        self.assertEqual(
            set(
                attempt.responses.values_list(
                    "subject_competency__subject_id",
                    flat=True,
                )
            ),
            {self.subject.pk},
        )

    def test_invalid_rating_does_not_save_responses(self):

        data = {
            **self.ratings,
            "subject": self.subject.pk,
        }

        data[f"rating_{self.mappings[0].pk}"] = "6"

        response = self.client.post(
            self.url,
            data,
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            AssessmentSession.objects.exists()
        )

        self.assertFalse(
            AssessmentResponse.objects.exists()
        )
