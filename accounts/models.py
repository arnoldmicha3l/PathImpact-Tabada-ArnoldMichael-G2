
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower, Trim


class CustomUser(AbstractUser):

    class Role(models.TextChoices):

        STUDENT = "student", "Student"
        ADMINISTRATOR = "administrator", "Administrator"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
    )

    class Meta(AbstractUser.Meta):

        constraints = [

            models.UniqueConstraint(
                Lower("username"),
                name="accounts_username_ci_unique",
            ),

            models.UniqueConstraint(
                Lower(Trim("email")),
                condition=~models.Q(email__regex=r"^\s*$"),
                name="accounts_email_ci_unique",
            ),

            models.CheckConstraint(
                condition=models.Q(
                    role__in=[
                        "student",
                        "administrator",
                    ]
                ),
                name="accounts_valid_role",
            ),

        ]


class StudentProfile(models.Model):

    class YearLevel(models.IntegerChoices):

        FIRST = 1, "First year"
        SECOND = 2, "Second year"
        THIRD = 3, "Third year"
        FOURTH = 4, "Fourth year"

    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )

    program = models.ForeignKey(
        "assessments.AcademicProgram",
        on_delete=models.PROTECT,
        related_name="student_profiles",
    )

    year_level = models.PositiveSmallIntegerField(
        choices=YearLevel.choices,
    )

    class Meta:

        constraints = [

            models.CheckConstraint(
                condition=models.Q(
                    year_level__range=(1, 4)
                ),
                name="valid_student_profile_year",
            ),

        ]

    def clean(self):

        super().clean()

        if self.user_id:

            if not CustomUser.objects.filter(
                pk=self.user_id,
                role=CustomUser.Role.STUDENT,
            ).exists():

                raise ValidationError({
                    "user": (
                        "Academic profiles are only "
                        "available to student accounts."
                    )
                })

    def __str__(self):

        return (
            f"{self.user.username} - "
            f"{self.program.code} - "
            f"{self.get_year_level_display()}"
        )

from .experience_models import StudentNotification, StudentOnboarding
