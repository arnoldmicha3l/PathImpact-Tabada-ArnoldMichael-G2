from django.db import transaction
from django.urls import reverse

from .experience_models import StudentNotification, StudentOnboarding
from .models import StudentProfile


def is_active_student(user):
    return bool(
        user.is_authenticated
        and user.is_active
        and getattr(user, "role", None) == "student"
    )


def create_notification(
    user,
    event_key,
    kind,
    title,
    message,
    destination="",
):
    if not is_active_student(user):
        return None

    notification, _ = StudentNotification.objects.get_or_create(
        user=user,
        event_key=event_key,
        defaults={
            "kind": kind,
            "title": title,
            "message": message,
            "destination": destination,
        },
    )

    return notification


@transaction.atomic
def synchronize_student_experience(user):
    if not is_active_student(user):
        return None

    from assessments.models import (
        AssessmentSession,
        ReviewRecommendation,
    )
    from assessments.eligibility import available_subjects

    onboarding, _ = StudentOnboarding.objects.get_or_create(
        user=user
    )

    # PATHIMPACT UX12E
    pending = []

    def queue_notification(
        user,
        event_key,
        kind,
        title,
        message,
        destination="",
    ):
        pending.append(
            StudentNotification(
                user=user,
                event_key=event_key,
                kind=kind,
                title=title,
                message=message,
                destination=destination,
            )
        )

    queue_notification(
        user=user,
        event_key="welcome-v1",
        kind=StudentNotification.Kind.WELCOME,
        title="Welcome to PathImpact",
        message=(
            "Explore your academic pathway, assess your "
            "competencies, and discover what to review next."
        ),
        destination=reverse("accounts:student_dashboard"),
    )

    profile = (
        StudentProfile.objects
        .select_related("program")
        .filter(user=user)
        .first()
    )

    if profile is None:
        queue_notification(
            user=user,
            event_key="profile-required-v1",
            kind=StudentNotification.Kind.PROFILE,
            title="Complete your academic profile",
            message=(
                "Select your academic program and year level "
                "to personalize your academic experience."
            ),
            destination=reverse("accounts:edit_profile"),
        )
    else:
        queue_notification(
            user=user,
            event_key="profile-completed-v1",
            kind=StudentNotification.Kind.PROFILE,
            title="Academic profile ready",
            message=(
                "Your academic profile is configured. "
                "You can now explore your registered program."
            ),
            destination=reverse("accounts:profile"),
        )

        if available_subjects(profile).exists():
            queue_notification(
                user=user,
                event_key=f"pathway-ready-{profile.program_id}",
                kind=StudentNotification.Kind.PATHWAY,
                title="Your academic pathway is ready",
                message=(
                    f"Explore the configured subjects and "
                    f"competencies for {profile.program.code}."
                ),
                destination=reverse(
                    "academic_pathway"
                ),
            )

    completed = (
        AssessmentSession.objects
        .filter(
            user=user,
            completed_at__isnull=False,
        )
        .order_by("-completed_at", "-pk")
    )

    completed_assessments = list(completed[:50])

    assessment_ids = [
        assessment.pk
        for assessment in completed_assessments
    ]

    recommendation_ids = set()

    if assessment_ids:
        recommendation_ids = set(
            ReviewRecommendation.objects
            .filter(
                response__assessment_id__in=assessment_ids
            )
            .order_by()
            .values_list(
                "response__assessment_id",
                flat=True,
            )
            .distinct()
        )

    for assessment in completed_assessments:
        queue_notification(
            user=user,
            event_key=f"assessment-completed-{assessment.pk}",
            kind=StudentNotification.Kind.ASSESSMENT,
            title="Assessment completed",
            message=(
                "Your competency self-assessment has been "
                "saved successfully. Explore your results."
            ),
            destination=(
                reverse("readiness_results")
                + f"?assessment={assessment.pk}"
            ),
        )

        has_recommendations = (
            assessment.pk in recommendation_ids
        )

        if has_recommendations:
            queue_notification(
                user=user,
                event_key=f"review-available-{assessment.pk}",
                kind=StudentNotification.Kind.REVIEW,
                title="Review recommendations available",
                message=(
                    "Your assessment identified competencies "
                    "that may benefit from further review."
                ),
                destination=(
                    reverse("review_recommendations")
                    + f"?assessment={assessment.pk}"
                ),
            )

    if pending:
        existing_keys = set(
            StudentNotification.objects
            .filter(
                user=user,
                event_key__in=[
                    item.event_key
                    for item in pending
                ],
            )
            .values_list("event_key", flat=True)
        )

        missing = [
            item
            for item in pending
            if item.event_key not in existing_keys
        ]

        if missing:
            StudentNotification.objects.bulk_create(
                missing,
                ignore_conflicts=True,
            )

    return onboarding


def get_student_experience(user):
    if not is_active_student(user):
        return None

    onboarding = synchronize_student_experience(user)

    notifications = StudentNotification.objects.filter(
        user=user
    )

    return {
        "notifications": list(notifications[:10]),
        "unread_count": notifications.filter(
            read_at__isnull=True
        ).count(),
        "show_onboarding": not onboarding.dismissed,
        "onboarding_completed": bool(onboarding.completed_at),
    }