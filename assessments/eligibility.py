
from dataclasses import dataclass

from accounts.models import StudentProfile

from .models import Subject, SubjectCompetency


SUPPORTED_PROGRAM_CODE = "BSIT"
SUPPORTED_SUBJECT_CODE = "CSIT226"

EXPECTED_COMPETENCY_CODES = frozenset(
    f"IM1-{number:02d}"
    for number in range(1, 9)
)


@dataclass(frozen=True)
class AssessmentEligibility:

    allowed: bool
    status: str
    message: str
    profile: StudentProfile | None = None
    subject: Subject | None = None


def get_assessment_eligibility(user):

    if (
        not user.is_authenticated
        or not user.is_active
        or user.role != "student"
    ):

        return AssessmentEligibility(
            allowed=False,
            status="access_denied",
            message=(
                "Competency assessments are "
                "available to active student accounts."
            ),
        )

    profile = (
        StudentProfile.objects
        .select_related("program")
        .filter(user=user)
        .first()
    )

    if profile is None:

        return AssessmentEligibility(
            allowed=False,
            status="profile_required",
            message=(
                "Complete your academic profile "
                "before starting a new assessment."
            ),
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

    if profile.program.code != SUPPORTED_PROGRAM_CODE:

        return AssessmentEligibility(
            allowed=False,
            status="unsupported_program",
            message=(
                "No competency assessment is currently "
                "available for your academic program."
            ),
            profile=profile,
        )

    subject = (
        Subject.objects
        .filter(
            program_id=profile.program_id,
            code=SUPPORTED_SUBJECT_CODE,
        )
        .first()
    )

    if subject is None:

        return AssessmentEligibility(
            allowed=False,
            status="subject_unavailable",
            message=(
                "The supported assessment subject "
                "is currently unavailable."
            ),
            profile=profile,
        )

    competency_codes = set(
        SubjectCompetency.objects
        .filter(subject=subject)
        .values_list(
            "competency__code",
            flat=True,
        )
    )

    if competency_codes != EXPECTED_COMPETENCY_CODES:

        return AssessmentEligibility(
            allowed=False,
            status="catalog_unavailable",
            message=(
                "The competency catalog is currently "
                "incomplete or has changed. "
                "Please contact the administrator."
            ),
            profile=profile,
            subject=subject,
        )

    return AssessmentEligibility(
        allowed=True,
        status="eligible",
        message=(
            "You may start your Information "
            "Management 1 competency self-assessment."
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
            competency__code__in=EXPECTED_COMPETENCY_CODES,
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
