from django.conf import settings
from django.db import models


class StudentNotification(models.Model):
    class Kind(models.TextChoices):
        WELCOME = "welcome", "Welcome"
        PROFILE = "profile", "Academic profile"
        PATHWAY = "pathway", "Academic pathway"
        ASSESSMENT = "assessment", "Assessment"
        REVIEW = "review", "Review recommendations"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_notifications",
    )

    event_key = models.CharField(max_length=150)
    kind = models.CharField(max_length=20, choices=Kind.choices)
    title = models.CharField(max_length=150)
    message = models.TextField()
    destination = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-created_at", "-pk")
        constraints = [
            models.UniqueConstraint(
                fields=("user", "event_key"),
                name="unique_student_notification_event",
            ),
        ]
        indexes = [
            models.Index(
                fields=("user", "read_at"),
                name="student_notification_read_idx",
            ),
        ]

    @property
    def is_read(self):
        return self.read_at is not None

    def __str__(self):
        return self.title


class StudentOnboarding(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_onboarding",
    )

    completed_at = models.DateTimeField(null=True, blank=True)
    skipped_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def dismissed(self):
        return bool(self.completed_at or self.skipped_at)

    def __str__(self):
        return f"Onboarding: {self.user_id}"