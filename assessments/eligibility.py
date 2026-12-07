from dataclasses import dataclass

from django.db.models import Count

from accounts.models import StudentProfile

from .models import Subject, SubjectCompetency


SUPPORTED_PROGRAM_CODE = "BSIT"

SUPPORTED_SUBJECT_CODE = "CSIT226"

EXPECTED_COMPETENCY_CODES = frozenset(
    f"IM1-{number:02d}"
    for number in range(1, 9)
)

LEGACY_SUBJECT_CODES = frozenset({
    "DB-FND",
})


@dataclass(frozen=True)
class AssessmentEligibility:

    allowed: bool

    status: str

    message: str

    profile: StudentProfile | None = None

    subject: Subject | None = None


def available_subjects(profile):

    if profile is None or not profile.program_id:

        return Subject.objects.none()

    return (
        Subject.objects
        .select_related("program")
        .filter(
            program_id=profile.program_id,
        )
        .exclude(
            code__in=LEGACY_SUBJECT_CODES,
        )
        .annotate(
            competency_count=Count(
                "subjectcompetency",
                distinct=True,
            )
        )
        .filter(
            competency_count__gt=0,
        )
        .order_by(
            "year_level",
            "semester",
            "code",
            "pk",
        )
    )


def get_assessment_eligibility(
    user,
    subject_id=None,
):

    if (
        not user.is_authenticated
        or not user.is_active
        or user.role != "student"
    ):

        return AssessmentEligibility(
            allowed=False,
            status="access_denied",
            message=(
                "Competency assessments are available "
                "to active student accounts."
            ),
        )

    profile = (
        StudentProfile.objects
        .select_related("program")
        .filter(user=user)
        .first()
    )

    if profile is None or not profile.program_id:

        return AssessmentEligibility(
            allowed=False,
            status="profile_required",
            message=(
                "Complete your academic profile before "
                "starting a new assessment."
            ),
            profile=profile,
        )

    if profile.year_level not in (1, 2, 3, 4):

        return AssessmentEligibility(
            allowed=False,
            status="invalid_profile",
            message=(
                "Update your academic year level "
                "before starting an assessment."
            ),
            profile=profile,
        )

    subjects = available_subjects(profile)

    if subject_id is None:

        subject = subjects.first()

    else:

        subject = subjects.filter(
            pk=subject_id,
        ).first()

    if subject is None:

        return AssessmentEligibility(
            allowed=False,
            status="subject_unavailable",
            message=(
                "No configured assessment is available "
                "for this subject in your academic program."
            ),
            profile=profile,
        )

    return AssessmentEligibility(
        allowed=True,
        status="eligible",
        message=(
            "Choose a configured subject "
            "to assess your competencies."
        ),
        profile=profile,
        subject=subject,
    )


def get_assessment_catalog(eligibility):

    if not eligibility.allowed:

        raise ValueError(
            "An eligible academic profile is required."
        )

    if eligibility.subject is None:

        raise ValueError(
            "An assessment subject is required."
        )

    return (
        SubjectCompetency.objects
        .filter(
            subject_id=eligibility.subject.pk,
        )
        .select_related(
            "competency",
            "subject",
        )
        .order_by(
            "competency__code",
            "pk",
        )
    )
