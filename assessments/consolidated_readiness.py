from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

from accounts.models import StudentProfile

from .models import (
    Subject,
    SubjectCompetency,
    SubjectPrerequisite,
    CompetencyImpact,
    AssessmentResponse,
)

from .eligibility import LEGACY_SUBJECT_CODES


def calculate_weighted_score(evidence):
    if not evidence:
        return None

    if any(item["rating"] is None for item in evidence):
        return None

    denominator = sum(
        item["relevance"] for item in evidence
    )

    if denominator <= 0:
        return None

    numerator = sum(
        item["rating"] * item["relevance"]
        for item in evidence
    )

    return (
        Decimal(numerator) / Decimal(denominator)
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


def build_consolidated_readiness(user):
    result = {
        "program": None,
        "profile_required": True,
        "subject_count": 0,
        "assessed_subject_count": 0,
        "mapping_count": 0,
        "rated_mapping_count": 0,
        "coverage": 0,
        "affected_count": 0,
        "insufficient_count": 0,
        "results": [],
        "recommendations": [],
        "subject_progress": [],
    }

    if (
        not user.is_authenticated
        or not user.is_active
        or user.role != "student"
    ):
        return result

    profile = (
        StudentProfile.objects
        .select_related("program")
        .filter(user=user)
        .first()
    )

    if not profile or not profile.program_id:
        return result

    program = profile.program

    result["program"] = program
    result["profile_required"] = False

    subjects = list(
        Subject.objects
        .filter(program=program)
        .exclude(code__in=LEGACY_SUBJECT_CODES)
        .order_by("year_level", "semester", "code", "pk")
    )

    subject_by_id = {
        subject.pk: subject for subject in subjects
    }

    mappings = list(
        SubjectCompetency.objects
        .filter(subject_id__in=subject_by_id)
        .select_related("subject", "competency")
        .order_by("subject__code", "competency__code")
    )

    mapping_by_id = {
        mapping.pk: mapping for mapping in mappings
    }

    latest = {}

    responses = (
        AssessmentResponse.objects
        .filter(
            assessment__user=user,
            assessment__completed_at__isnull=False,
            subject_competency_id__in=mapping_by_id,
        )
        .select_related("assessment")
        .order_by(
            "-assessment__completed_at",
            "-assessment_id",
            "-pk",
        )
    )

    for response in responses.iterator():
        mapping_id = response.subject_competency_id

        if mapping_id not in latest:
            latest[mapping_id] = response

    result["subject_count"] = len(subjects)
    result["mapping_count"] = len(mappings)
    result["rated_mapping_count"] = len(latest)

    if mappings:
        result["coverage"] = round(
            len(latest) / len(mappings) * 100,
            1,
        )

    mappings_by_subject = defaultdict(list)

    for mapping in mappings:
        mappings_by_subject[mapping.subject_id].append(
            mapping.pk
        )

    for subject in subjects:
        ids = mappings_by_subject[subject.pk]

        rated = sum(
            mapping_id in latest
            for mapping_id in ids
        )

        if not ids:
            status = "Not configured"
        elif rated == len(ids):
            status = "Evidence complete"
        elif rated:
            status = "Partially assessed"
        else:
            status = "Not assessed"

        if rated:
            result["assessed_subject_count"] += 1

        result["subject_progress"].append({
            "subject": subject,
            "rated": rated,
            "required": len(ids),
            "status": status,
        })

    relationships = list(
        SubjectPrerequisite.objects
        .filter(
            prerequisite_id__in=subject_by_id,
            successor_id__in=subject_by_id,
        )
        .select_related("prerequisite", "successor")
    )

    relationship_by_id = {
        relationship.pk: relationship
        for relationship in relationships
    }

    impacts = (
        CompetencyImpact.objects
        .filter(prerequisite_id__in=relationship_by_id)
        .select_related(
            "subject_competency__competency",
            "subject_competency__subject",
        )
        .order_by("pk")
    )

    evidence_by_target = defaultdict(list)
    configured_relationships = set()

    for impact in impacts:
        relationship = relationship_by_id[
            impact.prerequisite_id
        ]

        mapping = mapping_by_id.get(
            impact.subject_competency_id
        )

        if mapping is None:
            continue

        if mapping.subject_id != relationship.prerequisite_id:
            continue

        if impact.relevance not in (1, 2, 3):
            continue

        configured_relationships.add(
            relationship.pk
        )

        response = latest.get(mapping.pk)

        rating = (
            response.self_rating
            if response is not None
            else None
        )

        if rating not in (1, 2, 3, 4, 5):
            rating = None

        item = {
            "source": mapping.subject,
            "competency": mapping.competency,
            "mapping_id": mapping.pk,
            "rating": rating,
            "relevance": impact.relevance,
            "assessment_id": (
                response.assessment_id
                if response is not None
                else None
            ),
            "gap": (
                rating is not None and rating <= 3
            ),
        }

        evidence_by_target[
            relationship.successor_id
        ].append(item)

    relationships_by_target = defaultdict(list)

    for relationship in relationships:
        relationships_by_target[
            relationship.successor_id
        ].append(relationship)

    recommendations = []

    for subject in subjects:
        links = relationships_by_target[subject.pk]

        if not links:
            continue

        evidence = evidence_by_target[subject.pk]

        missing_configuration = sum(
            link.pk not in configured_relationships
            for link in links
        )

        missing = sum(
            item["rating"] is None
            for item in evidence
        )

        gaps = [
            item for item in evidence
            if item["gap"]
        ]

        affected = bool(gaps)

        score = (
            None
            if missing_configuration
            else calculate_weighted_score(evidence)
        )

        if score is None:
            status = "Insufficient information"
            result["insufficient_count"] += 1
        elif affected:
            status = "Review recommended"
        else:
            status = "No identified competency gaps"

        if affected:
            result["affected_count"] += 1

        result["results"].append({
            "subject": subject,
            "score": score,
            "status": status,
            "affected": affected,
            "required_count": len(evidence),
            "rated_count": len(evidence) - missing,
            "missing_count": missing,
            "gap_count": len(gaps),
            "unconfigured_links": missing_configuration,
            "evidence": evidence,
        })

        for item in gaps:
            recommendations.append({
                "subject": subject,
                "source": item["source"],
                "competency": item["competency"],
                "rating": item["rating"],
                "relevance": item["relevance"],
                "priority_score": (
                    (5 - item["rating"])
                    * item["relevance"]
                ),
                "assessment_id": item["assessment_id"],
            })

    result["results"].sort(
        key=lambda item: (
            not item["affected"],
            item["score"] is None,
            item["score"] or Decimal("0"),
            item["subject"].code,
        )
    )

    recommendations.sort(
        key=lambda item: (
            -item["priority_score"],
            item["subject"].code,
            item["source"].code,
            item["competency"].code,
        )
    )

    result["recommendations"] = recommendations

    return result
