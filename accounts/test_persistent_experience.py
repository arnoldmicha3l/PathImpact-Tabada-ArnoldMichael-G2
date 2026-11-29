from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from assessments.models import AssessmentSession

from .experience_models import (
    StudentNotification,
    StudentOnboarding,
)
from .experience_services import (
    create_notification,
    get_student_experience,
    synchronize_student_experience,
)


User = get_user_model()


class PersistentExperienceTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user(
            username="experience_student",
            email="experience_student@example.com",
            role="student",
        )

        cls.other_student = User.objects.create_user(
            username="experience_other",
            email="experience_other@example.com",
            role="student",
        )

        cls.administrator = User.objects.create_user(
            username="experience_admin",
            email="experience_admin@example.com",
            role="administrator",
        )

    def setUp(self):
        self.client.force_login(self.student)

    def notification(self, user=None, key="test-event"):
        return create_notification(
            user=user or self.student,
            event_key=key,
            kind=StudentNotification.Kind.WELCOME,
            title="Test notification",
            message="Test notification message.",
            destination=reverse(
                "accounts:student_dashboard"
            ),
        )

    def test_01_welcome_notification_created(self):
        synchronize_student_experience(self.student)

        self.assertTrue(
            StudentNotification.objects.filter(
                user=self.student,
                event_key="welcome-v1",
            ).exists()
        )

    def test_02_welcome_notification_not_duplicated(self):
        synchronize_student_experience(self.student)
        synchronize_student_experience(self.student)

        self.assertEqual(
            StudentNotification.objects.filter(
                user=self.student,
                event_key="welcome-v1",
            ).count(),
            1,
        )

    def test_03_event_creation_is_idempotent(self):
        first = self.notification()
        second = self.notification()

        self.assertEqual(first.pk, second.pk)

    def test_04_event_keys_are_account_specific(self):
        first = self.notification(self.student)
        second = self.notification(self.other_student)

        self.assertNotEqual(first.pk, second.pk)

    def test_05_notification_initially_unread(self):
        notification = self.notification()

        self.assertIsNone(notification.read_at)
        self.assertFalse(notification.is_read)

    def test_06_notification_read_status(self):
        notification = self.notification()

        notification.read_at = timezone.now()
        notification.save(update_fields=["read_at"])

        self.assertTrue(notification.is_read)

    def test_07_unread_counter_matches_database(self):
        self.notification()

        experience = get_student_experience(self.student)

        expected = StudentNotification.objects.filter(
            user=self.student,
            read_at__isnull=True,
        ).count()

        self.assertEqual(
            experience["unread_count"],
            expected,
        )

    def test_08_other_student_notifications_are_private(self):
        notification = self.notification(self.other_student)

        experience = get_student_experience(self.student)

        visible_ids = {
            item.pk for item in experience["notifications"]
        }

        self.assertNotIn(notification.pk, visible_ids)

    def test_09_notification_center_available(self):
        response = self.client.get(
            reverse("accounts:notifications")
        )

        self.assertEqual(response.status_code, 200)

    def test_10_guest_notification_center_redirects(self):
        self.client.logout()

        response = self.client.get(
            reverse("accounts:notifications")
        )

        self.assertEqual(response.status_code, 302)

    def test_11_administrator_notification_center_forbidden(self):
        self.client.force_login(self.administrator)

        response = self.client.get(
            reverse("accounts:notifications")
        )

        self.assertEqual(response.status_code, 403)

    def test_12_mark_own_notification_read(self):
        notification = self.notification()

        response = self.client.post(
            reverse(
                "accounts:notification_read",
                kwargs={"pk": notification.pk},
            )
        )

        notification.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertIsNotNone(notification.read_at)

    def test_13_cannot_mark_other_students_notification(self):
        notification = self.notification(self.other_student)

        response = self.client.post(
            reverse(
                "accounts:notification_read",
                kwargs={"pk": notification.pk},
            )
        )

        notification.refresh_from_db()

        self.assertEqual(response.status_code, 404)
        self.assertIsNone(notification.read_at)

    def test_14_mark_read_requires_post(self):
        notification = self.notification()

        response = self.client.get(
            reverse(
                "accounts:notification_read",
                kwargs={"pk": notification.pk},
            )
        )

        notification.refresh_from_db()

        self.assertEqual(response.status_code, 405)
        self.assertIsNone(notification.read_at)

    def test_15_mark_all_read_is_account_specific(self):
        own = self.notification(self.student)
        other = self.notification(self.other_student)

        response = self.client.post(
            reverse("accounts:notifications_read_all")
        )

        own.refresh_from_db()
        other.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertIsNotNone(own.read_at)
        self.assertIsNone(other.read_at)

    def test_16_mark_all_requires_post(self):
        response = self.client.get(
            reverse("accounts:notifications_read_all")
        )

        self.assertEqual(response.status_code, 405)

    def test_17_mark_read_requires_csrf(self):
        notification = self.notification()

        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)

        response = client.post(
            reverse(
                "accounts:notification_read",
                kwargs={"pk": notification.pk},
            )
        )

        self.assertEqual(response.status_code, 403)

    def test_18_external_redirect_is_rejected(self):
        notification = self.notification()

        response = self.client.post(
            reverse(
                "accounts:notification_read",
                kwargs={"pk": notification.pk},
            ),
            {"next": "https://example.com/"},
        )

        self.assertEqual(
            response.url,
            reverse("accounts:notifications"),
        )

    def test_19_first_visit_enables_onboarding(self):
        experience = get_student_experience(self.student)

        self.assertTrue(experience["show_onboarding"])

    def test_20_onboarding_record_is_unique(self):
        synchronize_student_experience(self.student)
        synchronize_student_experience(self.student)

        self.assertEqual(
            StudentOnboarding.objects.filter(
                user=self.student
            ).count(),
            1,
        )

    def test_21_onboarding_completion_is_saved(self):
        response = self.client.post(
            reverse("accounts:onboarding_update"),
            {"action": "complete"},
        )

        onboarding = StudentOnboarding.objects.get(
            user=self.student
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(onboarding.completed_at)

    def test_22_completed_onboarding_does_not_auto_open(self):
        self.client.post(
            reverse("accounts:onboarding_update"),
            {"action": "complete"},
        )

        experience = get_student_experience(self.student)

        self.assertFalse(experience["show_onboarding"])
        self.assertTrue(experience["onboarding_completed"])

    def test_23_skipped_onboarding_is_persistent(self):
        self.client.post(
            reverse("accounts:onboarding_update"),
            {"action": "skip"},
        )

        onboarding = StudentOnboarding.objects.get(
            user=self.student
        )

        self.assertIsNotNone(onboarding.skipped_at)
        self.assertIsNone(onboarding.completed_at)

        experience = get_student_experience(self.student)

        self.assertFalse(experience["show_onboarding"])

    def test_24_invalid_onboarding_action_rejected(self):
        response = self.client.post(
            reverse("accounts:onboarding_update"),
            {"action": "invalid"},
        )

        self.assertEqual(response.status_code, 400)

    def test_25_onboarding_requires_post(self):
        response = self.client.get(
            reverse("accounts:onboarding_update")
        )

        self.assertEqual(response.status_code, 405)

    def test_26_onboarding_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)

        response = client.post(
            reverse("accounts:onboarding_update"),
            {"action": "complete"},
        )

        self.assertEqual(response.status_code, 403)

    def test_27_onboarding_is_account_specific(self):
        self.client.post(
            reverse("accounts:onboarding_update"),
            {
                "action": "complete",
                "user_id": self.other_student.pk,
            },
        )

        self.assertFalse(
            StudentOnboarding.objects.filter(
                user=self.other_student,
                completed_at__isnull=False,
            ).exists()
        )

    def test_28_administrator_has_no_student_experience(self):
        self.assertIsNone(
            get_student_experience(self.administrator)
        )

        self.assertFalse(
            StudentNotification.objects.filter(
                user=self.administrator
            ).exists()
        )

    def test_29_anonymous_has_no_student_experience(self):
        self.assertIsNone(
            get_student_experience(AnonymousUser())
        )

    def test_30_completed_assessment_generates_notification(self):
        assessment = AssessmentSession.objects.create(
            user=self.student,
            completed_at=timezone.now(),
        )

        synchronize_student_experience(self.student)

        self.assertTrue(
            StudentNotification.objects.filter(
                user=self.student,
                event_key=f"assessment-completed-{assessment.pk}",
            ).exists()
        )