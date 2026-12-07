
from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from accounts.experience_models import StudentNotification


class LiveNotificationTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()

        cls.student = User.objects.create_user(
            username="ux15_student",
            email="ux15_student@example.test",
            password="TemporaryTestPassword123!",
            role="student",
        )

        cls.other = User.objects.create_user(
            username="ux15_other",
            email="ux15_other@example.test",
            password="TemporaryTestPassword123!",
            role="student",
        )

        cls.administrator = User.objects.create_user(
            username="ux15_admin",
            email="ux15_admin@example.test",
            password="TemporaryTestPassword123!",
            role="administrator",
        )

        cls.notification = StudentNotification.objects.create(
            user=cls.student,
            event_key="ux15-test-own",
            kind="welcome",
            title="Student notification",
            message="Own notification message",
        )

        cls.private_notification = StudentNotification.objects.create(
            user=cls.other,
            event_key="ux15-test-private",
            kind="welcome",
            title="Private notification",
            message="Another student's private message",
        )

    def setUp(self):
        self.feed = reverse("accounts:notification_feed")
        self.mark_all = reverse("accounts:notifications_read_all")
        self.client.force_login(self.student)

    def test_01_feed_available(self):
        response = self.client.get(self.feed)
        self.assertEqual(response.status_code, 200)
        self.assertIn("notifications", response.json())
        self.assertIn("unread_count", response.json())

    def test_02_notification_ownership(self):
        data = self.client.get(self.feed).json()
        ids = [item["id"] for item in data["notifications"]]
        self.assertIn(self.notification.pk, ids)
        self.assertNotIn(self.private_notification.pk, ids)

    def test_03_correct_unread_count(self):
        data = self.client.get(self.feed).json()
        self.assertEqual(data["unread_count"], 1)

    def test_04_anonymous_access_denied(self):
        self.client.logout()
        response = self.client.get(self.feed)
        self.assertIn(response.status_code, (302, 401, 403))

    def test_05_administrator_access_denied(self):
        self.client.force_login(self.administrator)
        response = self.client.get(self.feed)
        self.assertIn(response.status_code, (302, 401, 403))

    def test_06_post_not_allowed(self):
        response = self.client.post(self.feed)
        self.assertEqual(response.status_code, 405)

    def test_07_feed_is_not_publicly_cached(self):
        response = self.client.get(self.feed)
        cache = response.headers.get("Cache-Control", "")
        self.assertIn("no-store", cache)

    def test_08_polling_does_not_create_notifications(self):
        before = StudentNotification.objects.count()

        for _ in range(5):
            self.assertEqual(
                self.client.get(self.feed).status_code,
                200,
            )

        self.assertEqual(
            StudentNotification.objects.count(),
            before,
        )

    def test_09_polling_does_not_mark_read(self):
        self.client.get(self.feed)
        self.notification.refresh_from_db()
        self.assertIsNone(self.notification.read_at)

    def test_10_feed_is_limited(self):
        for index in range(15):
            StudentNotification.objects.create(
                user=self.student,
                event_key=f"ux15-extra-{index}",
                kind="welcome",
                title=f"Notification {index}",
                message="Test notification",
            )

        data = self.client.get(self.feed).json()
        self.assertEqual(len(data["notifications"]), 10)
        self.assertEqual(data["unread_count"], 16)

    def test_11_mark_all_json_response(self):
        response = self.client.post(
            self.mark_all,
            HTTP_ACCEPT="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])

    def test_12_mark_all_preserves_other_students(self):
        self.client.post(
            self.mark_all,
            HTTP_ACCEPT="application/json",
        )

        self.notification.refresh_from_db()
        self.private_notification.refresh_from_db()

        self.assertIsNotNone(self.notification.read_at)
        self.assertIsNone(self.private_notification.read_at)

    def test_13_mark_all_updates_feed(self):
        self.client.post(
            self.mark_all,
            HTTP_ACCEPT="application/json",
        )

        data = self.client.get(self.feed).json()
        self.assertEqual(data["unread_count"], 0)

    def test_14_mark_all_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)

        response = client.post(
            self.mark_all,
            HTTP_ACCEPT="application/json",
        )

        self.assertEqual(response.status_code, 403)

    def test_15_mark_all_rejects_get(self):
        response = self.client.get(self.mark_all)
        self.assertEqual(response.status_code, 405)

    def test_16_existing_read_state_preserved(self):
        timestamp = timezone.now()

        StudentNotification.objects.filter(
            pk=self.notification.pk
        ).update(read_at=timestamp)

        data = self.client.get(self.feed).json()

        self.assertEqual(data["unread_count"], 0)
        self.assertTrue(data["notifications"][0]["is_read"])

        self.notification.refresh_from_db()
        self.assertEqual(self.notification.read_at, timestamp)

    def test_17_private_notification_cannot_be_opened(self):
        url = reverse(
            "accounts:notification_read",
            args=[self.private_notification.pk],
        )

        response = self.client.post(url, {"open": "1"})
        self.assertEqual(response.status_code, 404)

        self.private_notification.refresh_from_db()
        self.assertIsNone(self.private_notification.read_at)
