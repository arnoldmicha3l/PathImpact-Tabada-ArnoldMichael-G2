from collections import defaultdict

from django.urls import reverse

from accounts.models import StudentProfile

from .curriculum_structure import get_subject_metadata
from .eligibility import LEGACY_SUBJECT_CODES
from .models import (
    Subject,
    SubjectCompetency,
    SubjectPrerequisite,
    AssessmentResponse,
    ReadinessResult,
)


def build_curriculum_map(user, assessment=None):

    empty = {
        "program": None,
        "nodes": [],
        "edges": [],
        "subject_count": 0,
        "relationship_count": 0,
        "competency_count": 0,
        "assessable_count": 0,
        "assessed_count": 0,
        "profile_required": True,
    }

    if (
        not user.is_authenticated
        or not user.is_active
        or user.role != "student"
    ):
        return empty

    profile = (
        StudentProfile.objects
        .select_related("program")
        .filter(user=user)
        .first()
    )

    if profile is None or not profile.program_id:
        return empty

    program = profile.program

    subjects = list(
        Subject.objects
        .filter(program=program)
        .exclude(code__in=LEGACY_SUBJECT_CODES)
        .order_by(
            "year_level",
            "semester",
            "code",
            "pk",
        )
    )

    subject_ids = {subject.pk for subject in subjects}

    mappings = defaultdict(list)

    for mapping in (
        SubjectCompetency.objects
        .filter(subject_id__in=subject_ids)
        .select_related("competency")
        .order_by("competency__code", "pk")
    ):
        mappings[mapping.subject_id].append({
            "code": mapping.competency.code,
            "name": mapping.competency.name,
            "description": mapping.competency.description,
        })

    relationships = list(
        SubjectPrerequisite.objects
        .filter(
            prerequisite_id__in=subject_ids,
            successor_id__in=subject_ids,
        )
        .order_by(
            "prerequisite_id",
            "successor_id",
        )
        .values_list(
            "prerequisite_id",
            "successor_id",
        )
    )

    incoming = defaultdict(list)
    outgoing = defaultdict(list)

    for source, target in relationships:
        outgoing[source].append(str(target))
        incoming[target].append(str(source))

    assessed_ids = set(
        AssessmentResponse.objects
        .filter(
            assessment__user=user,
            assessment__completed_at__isnull=False,
            subject_competency__subject_id__in=subject_ids,
        )
        .values_list(
            "subject_competency__subject_id",
            flat=True,
        )
        .distinct()
    )

    readiness = {}

    if (
        assessment is not None
        and assessment.user_id == user.pk
        and assessment.completed_at is not None
    ):
        for result in (
            ReadinessResult.objects
            .filter(
                assessment=assessment,
                succeeding_subject_id__in=subject_ids,
            )
        ):
            readiness[result.succeeding_subject_id] = {
                "level": result.readiness_level,
                "score": (
                    float(result.readiness_score)
                    if result.readiness_score is not None
                    else None
                ),
                "affected": result.is_affected,
            }

    nodes = []

    for subject in subjects:

        metadata = (
            get_subject_metadata(
                program.code,
                subject.code,
            )
            or {}
        )

        competencies = mappings[subject.pk]

        assessable = (
            bool(competencies)
            and profile.year_level in (1, 2, 3, 4)
        )

        assessment_url = ""

        if assessable:
            assessment_url = (
                reverse("assessment_create")
                + f"?subject={subject.pk}"
            )

        nodes.append({
            "id": str(subject.pk),
            "code": subject.code,
            "name": subject.name,
            "year": subject.year_level if subject.year_level in (1, 2, 3, 4) else 0,
            "semester": subject.semester if subject.semester in (1, 2, 3) else 0,
            "units": subject.units,
            "kind": metadata.get(
                "kind",
                "curriculum_subject",
            ),
            "group": metadata.get("group"),
            "alternatives": list(
                metadata.get("alternatives", ())
            ),
            "year_requirement": metadata.get(
                "year_requirement",
                "",
            ),
            "competencies": competencies,
            "competency_count": len(competencies),
            "assessable": assessable,
            "assessed": subject.pk in assessed_ids,
            "assessment_url": assessment_url,
            "prerequisites": incoming[subject.pk],
            "successors": outgoing[subject.pk],
            "readiness": readiness.get(subject.pk),
        })

    return {
        "program": {
            "code": program.code,
            "name": program.name,
        },
        "nodes": nodes,
        "edges": [
            {
                "source": str(source),
                "target": str(target),
            }
            for source, target in relationships
        ],
        "current_year": profile.year_level,
        "subject_count": len(nodes),
        "relationship_count": len(relationships),
        "competency_count": sum(
            node["competency_count"]
            for node in nodes
        ),
        "assessable_count": sum(
            node["assessable"]
            for node in nodes
        ),
        "assessed_count": sum(
            node["assessed"]
            for node in nodes
        ),
        "profile_required": False,
    }
