
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.http import QueryDict
from django.test import TestCase
from django.urls import reverse

from accounts.models import StudentProfile

from .eligibility import (
    get_assessment_eligibility,
    get_assessment_catalog,
)

from .forms import AssessmentForm

from .models import (
    AcademicProgram,
    Subject,
    Competency,
    SubjectCompetency,
    AssessmentSession,
    AssessmentResponse,
)


User = get_user_model()


class AssessmentValidationTests(TestCase):

    # =====================================================
    # TEST DATA SETUP
    # =====================================================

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

        cls.student = User.objects.create_user(
            username="validation_learner",
            email="learner-validation@example.test",
            role="student",
        )

        cls.program = AcademicProgram.objects.get(
            code="BSIT"
        )

        StudentProfile.objects.create(
            user=cls.student,
            program=cls.program,
            year_level=3,
        )

        eligibility = get_assessment_eligibility(
            cls.student
        )

        cls.catalog = list(
            get_assessment_catalog(eligibility)
        )

        if len(cls.catalog) != 8:
            raise AssertionError(
                "Expected eight IM1 competencies."
            )

        cls.subject = eligibility.subject

        cls.mapping = cls.catalog[0]

        cls.competency = cls.mapping.competency

        cls.ratings = {
            f"rating_{item.pk}": "3"
            for item in cls.catalog
        }

        # Preserve a historical prototype mapping for
        # testing backward-compatible assessment editing.

        cls.legacy_subject, _ = (
            Subject.objects.get_or_create(
                program=cls.program,
                code="DB-FND",
                defaults={
                    "name": "Database Foundations",
                },
            )
        )

        cls.legacy_competency = Competency.objects.create(
            code="VALIDATION-DB-01",
            name="Validation competency",
            description="Demonstrate database fundamentals.",
        )

        cls.legacy_mapping = SubjectCompetency.objects.create(
            subject=cls.legacy_subject,
            competency=cls.legacy_competency,
        )

    # =====================================================
    # TEST 01 | VALID ASSESSMENT FORM
    # =====================================================

    def test_valid_assessment_form(self):

        form = AssessmentForm(
            data=self.ratings,
            competencies=self.catalog,
        )

        self.assertTrue(
            form.is_valid(),
            form.errors,
        )

    # =====================================================
    # TEST 02 | EMPTY CATALOG
    # =====================================================

    def test_empty_catalog_rejected(self):

        form = AssessmentForm(
            data={},
            competencies=[],
        )

        self.assertFalse(form.is_valid())

        self.assertEqual(
            form.non_field_errors().as_data()[0].code,
            "empty_catalog",
        )

    # =====================================================
    # TEST 03 | UNEXPECTED COMPETENCY
    # =====================================================

    def test_unexpected_competency_rejected(self):

        data = self.ratings.copy()

        data["rating_invalid"] = "5"

        form = AssessmentForm(
            data=data,
            competencies=self.catalog,
        )

        self.assertFalse(form.is_valid())

        self.assertEqual(
            form.non_field_errors().as_data()[0].code,
            "unexpected_competency",
        )

    # =====================================================
    # TEST 04 | DUPLICATE RATING
    # =====================================================

    def test_duplicate_rating_rejected(self):

        data = QueryDict("", mutable=True)

        data.update(self.ratings)

        field_name = f"rating_{self.mapping.pk}"

        data.setlist(
            field_name,
            ["1", "5"],
        )

        form = AssessmentForm(
            data=data,
            competencies=self.catalog,
        )

        self.assertFalse(form.is_valid())

        self.assertEqual(
            form.errors.as_data()[field_name][0].code,
            "duplicate_rating",
        )

    # =====================================================
    # TEST 05 | FRACTIONAL RATING
    # =====================================================

    def test_fractional_rating_rejected(self):

        data = self.ratings.copy()

        data[f"rating_{self.mapping.pk}"] = "3.5"

        form = AssessmentForm(
            data=data,
            competencies=self.catalog,
        )

        self.assertFalse(form.is_valid())

    # =====================================================
    # TEST 06 | INVALID FORM CANNOT GENERATE RESPONSES
    # =====================================================

    def test_invalid_form_cannot_generate_responses(self):

        form = AssessmentForm(
            data={},
            competencies=self.catalog,
        )

        attempt = AssessmentSession.objects.create(
            user=self.student
        )

        with self.assertRaises(ValueError):

            form.responses(attempt)

        self.assertFalse(
            attempt.responses.exists()
        )

    # =====================================================
    # TEST 07 | UNEXPECTED RATING DOES NOT CREATE RECORDS
    # =====================================================

    def test_unexpected_rating_creates_no_assessment(self):

        self.client.force_login(self.student)

        data = self.ratings.copy()

        data["rating_invalid"] = "5"

        before = AssessmentSession.objects.count()

        responses_before = AssessmentResponse.objects.count()

        response = self.client.post(
            reverse("assessment_create"),
            {**(data), "subject": get_assessment_eligibility(self.student).subject.pk},
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertTrue(
            response.context["form"].non_field_errors()
        )

        self.assertEqual(
            response.context["form"]
            .non_field_errors()
            .as_data()[0].code,
            "unexpected_competency",
        )

        self.assertEqual(
            AssessmentSession.objects.count(),
            before,
        )

        self.assertEqual(
            AssessmentResponse.objects.count(),
            responses_before,
        )

    # =====================================================
    # TEST 08 | DUPLICATE RATING DOES NOT CREATE RECORDS
    # =====================================================

    def test_duplicate_rating_creates_no_assessment(self):

        self.client.force_login(self.student)

        data = self.ratings.copy()

        field_name = f"rating_{self.mapping.pk}"

        data[field_name] = ["1", "5"]

        before = AssessmentSession.objects.count()

        responses_before = AssessmentResponse.objects.count()

        response = self.client.post(
            reverse("assessment_create"),
            {**(data), "subject": get_assessment_eligibility(self.student).subject.pk},
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            response.context["form"]
            .errors.as_data()[field_name][0].code,
            "duplicate_rating",
        )

        self.assertEqual(
            AssessmentSession.objects.count(),
            before,
        )

        self.assertEqual(
            AssessmentResponse.objects.count(),
            responses_before,
        )

    # =====================================================
    # TEST 09 | INVALID HISTORICAL ASSESSMENT EDIT
    # =====================================================

    def test_invalid_edit_preserves_existing_responses(self):

        self.client.force_login(self.student)

        attempt = AssessmentSession.objects.create(
            user=self.student
        )

        AssessmentResponse.objects.create(
            assessment=attempt,
            subject_competency=self.legacy_mapping,
            self_rating=3,
        )

        before = list(
            attempt.responses.values()
        )

        response = self.client.post(
            reverse(
                "assessment_edit",
                args=[attempt.pk],
            ),
            {
                f"rating_{self.legacy_mapping.pk}": "9",
            },
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            list(attempt.responses.values()),
            before,
        )

        attempt.refresh_from_db()

        self.assertIsNone(
            attempt.completed_at
        )

    # =====================================================
    # TEST 10 | VALID RATING BOUNDARIES
    # =====================================================

    def test_valid_rating_boundaries(self):

        for rating in ("1", "5"):

            with self.subTest(rating=rating):

                form = AssessmentForm(
                    data={
                        key: rating
                        for key in self.ratings
                    },
                    competencies=self.catalog,
                )

                self.assertTrue(
                    form.is_valid(),
                    form.errors,
                )


from .eligibility import get_assessment_eligibility
