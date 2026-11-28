
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from accounts.forms import RegistrationForm
from accounts.models import CustomUser, StudentProfile
from assessments.models import AcademicProgram


class StudentAcademicProfileTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.program, _ = AcademicProgram.objects.get_or_create(
            code="BSIT",
            defaults={
                "name": "BS Information Technology",
            },
        )

        cls.student = CustomUser.objects.create_user(
            username="profile_student",
            email="profile_student@example.test",
            password="Profile-Test!9274",
            role=CustomUser.Role.STUDENT,
        )

        cls.other_student = CustomUser.objects.create_user(
            username="other_profile_student",
            email="other_profile@example.test",
            password="Profile-Test!9274",
            role=CustomUser.Role.STUDENT,
        )

        cls.administrator = CustomUser.objects.create_user(
            username="profile_admin",
            email="profile_admin@example.test",
            password="Profile-Test!9274",
            role=CustomUser.Role.ADMINISTRATOR,
        )

    def registration_data(self, **overrides):

        data = {
            "username": "new_profile_student",
            "email": "new_profile@example.test",
            "password1": "Academic-Test!9274",
            "password2": "Academic-Test!9274",
            "program": str(self.program.pk),
            "year_level": "3",
        }

        data.update(overrides)
        return data

    def profile_data(self, **overrides):

        data = {
            "first_name": "Academic",
            "last_name": "Student",
            "email": self.student.email,
            "program": str(self.program.pk),
            "year_level": "3",
        }

        data.update(overrides)
        return data

    def create_profile(self, user=None, year=2):

        return StudentProfile.objects.create(
            user=user or self.student,
            program=self.program,
            year_level=year,
        )

    def test_valid_profile_model(self):

        profile = StudentProfile(
            user=self.student,
            program=self.program,
            year_level=3,
        )

        profile.full_clean()
        profile.save()

        self.assertEqual(profile.user, self.student)
        self.assertEqual(profile.program, self.program)
        self.assertEqual(profile.year_level, 3)

    def test_invalid_year_model_validation(self):

        profile = StudentProfile(
            user=self.student,
            program=self.program,
            year_level=5,
        )

        with self.assertRaises(ValidationError):
            profile.full_clean()

    def test_invalid_year_database_constraint(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_profile(year=5)

    def test_duplicate_profile_database_constraint(self):

        self.create_profile()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_profile()

        self.assertEqual(
            StudentProfile.objects.filter(
                user=self.student
            ).count(),
            1,
        )

    def test_administrator_profile_model_rejected(self):

        profile = StudentProfile(
            user=self.administrator,
            program=self.program,
            year_level=3,
        )

        with self.assertRaises(ValidationError):
            profile.full_clean()

    def test_registration_creates_academic_profile(self):

        response = self.client.post(
            reverse("accounts:register"),
            self.registration_data(),
        )

        self.assertRedirects(
            response,
            reverse("accounts:login"),
            fetch_redirect_response=False,
        )

        user = CustomUser.objects.get(
            username="new_profile_student"
        )

        profile = StudentProfile.objects.get(user=user)

        self.assertEqual(user.role, CustomUser.Role.STUDENT)
        self.assertEqual(profile.program, self.program)
        self.assertEqual(profile.year_level, 3)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_registration_requires_program(self):

        form = RegistrationForm(
            data=self.registration_data(program="")
        )

        self.assertFalse(form.is_valid())
        self.assertIn("program", form.errors)

    def test_registration_requires_year(self):

        form = RegistrationForm(
            data=self.registration_data(year_level="")
        )

        self.assertFalse(form.is_valid())
        self.assertIn("year_level", form.errors)

    def test_registration_rejects_invalid_program(self):

        form = RegistrationForm(
            data=self.registration_data(program="invalid")
        )

        self.assertFalse(form.is_valid())
        self.assertIn("program", form.errors)

    def test_registration_rejects_invalid_year(self):

        form = RegistrationForm(
            data=self.registration_data(year_level="5")
        )

        self.assertFalse(form.is_valid())
        self.assertIn("year_level", form.errors)

    def test_invalid_registration_creates_no_account(self):

        response = self.client.post(
            reverse("accounts:register"),
            self.registration_data(year_level="9"),
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            CustomUser.objects.filter(
                username="new_profile_student"
            ).exists()
        )

    def test_existing_student_can_view_incomplete_profile(self):

        self.client.force_login(self.student)

        response = self.client.get(
            reverse("accounts:profile")
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Complete your academic profile",
        )

    def test_existing_student_can_complete_profile(self):

        self.client.force_login(self.student)

        response = self.client.post(
            reverse("accounts:edit_profile"),
            self.profile_data(),
        )

        self.assertRedirects(
            response,
            reverse("accounts:profile"),
            fetch_redirect_response=False,
        )

        profile = StudentProfile.objects.get(
            user=self.student
        )

        self.assertEqual(profile.program, self.program)
        self.assertEqual(profile.year_level, 3)

    def test_student_can_update_year_level(self):

        profile = self.create_profile(year=2)

        self.client.force_login(self.student)

        response = self.client.post(
            reverse("accounts:edit_profile"),
            self.profile_data(year_level="4"),
        )

        self.assertRedirects(
            response,
            reverse("accounts:profile"),
            fetch_redirect_response=False,
        )

        profile.refresh_from_db()

        self.assertEqual(profile.year_level, 4)

        self.assertEqual(
            StudentProfile.objects.filter(
                user=self.student
            ).count(),
            1,
        )

    def test_invalid_academic_update_preserves_personal_data(self):

        profile = self.create_profile(year=2)

        original_name = self.student.first_name
        original_email = self.student.email

        self.client.force_login(self.student)

        response = self.client.post(
            reverse("accounts:edit_profile"),
            self.profile_data(
                first_name="Should Not Save",
                email="changed@example.test",
                year_level="9",
            ),
        )

        self.assertEqual(response.status_code, 200)

        self.student.refresh_from_db()
        profile.refresh_from_db()

        self.assertEqual(
            self.student.first_name,
            original_name,
        )

        self.assertEqual(
            self.student.email,
            original_email,
        )

        self.assertEqual(profile.year_level, 2)

    def test_invalid_personal_update_preserves_academic_data(self):

        profile = self.create_profile(year=2)

        self.client.force_login(self.student)

        response = self.client.post(
            reverse("accounts:edit_profile"),
            self.profile_data(
                email=self.other_student.email,
                year_level="4",
            ),
        )

        self.assertEqual(response.status_code, 200)

        profile.refresh_from_db()

        self.assertEqual(profile.year_level, 2)

    def test_profile_update_cannot_modify_another_student(self):

        self.create_profile(year=2)

        other_profile = self.create_profile(
            user=self.other_student,
            year=1,
        )

        self.client.force_login(self.student)

        response = self.client.post(
            reverse("accounts:edit_profile"),
            self.profile_data(
                user=str(self.other_student.pk),
                user_id=str(self.other_student.pk),
                profile_id=str(other_profile.pk),
                year_level="4",
            ),
        )

        self.assertRedirects(
            response,
            reverse("accounts:profile"),
            fetch_redirect_response=False,
        )

        other_profile.refresh_from_db()

        self.assertEqual(other_profile.year_level, 1)

        self.assertEqual(
            StudentProfile.objects.get(
                user=self.student
            ).year_level,
            4,
        )

    def test_administrator_does_not_require_academic_profile(self):

        self.client.force_login(self.administrator)

        response = self.client.get(
            reverse("accounts:edit_profile")
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context["academic_form"])

        self.assertFalse(
            StudentProfile.objects.filter(
                user=self.administrator
            ).exists()
        )

    def test_administrator_cannot_create_profile_through_post(self):

        self.client.force_login(self.administrator)

        response = self.client.post(
            reverse("accounts:edit_profile"),
            {
                "first_name": "Admin",
                "last_name": "Account",
                "email": self.administrator.email,
                "program": str(self.program.pk),
                "year_level": "3",
            },
        )

        self.assertRedirects(
            response,
            reverse("accounts:profile"),
            fetch_redirect_response=False,
        )

        self.assertFalse(
            StudentProfile.objects.filter(
                user=self.administrator
            ).exists()
        )

    def test_guest_cannot_access_profile(self):

        response = self.client.get(
            reverse("accounts:profile")
        )

        self.assertEqual(response.status_code, 302)

        self.assertIn(
            reverse("accounts:login"),
            response.url,
        )

    def test_guest_cannot_update_profile(self):

        response = self.client.post(
            reverse("accounts:edit_profile"),
            self.profile_data(),
        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(
            StudentProfile.objects.filter(
                user=self.student
            ).exists()
        )
