from collections import defaultdict

from assessments.consolidated_readiness import (
    build_consolidated_readiness,
)

from assessments.review_plan import (
    build_review_plan,
)

from assessments.curriculum_structure import (
    get_curriculum_summary,
)

from assessments.models import (
    AssessmentSession,
)


def calculate_percentage(completed, total):

    if total <= 0:
        return 0

    return round(
        min(100, max(0, completed / total * 100)),
        1,
    )


def build_year_progress(subject_progress):

    groups = defaultdict(
        lambda: {
            "subject_count": 0,
            "assessed_count": 0,
            "complete_count": 0,
            "mapping_count": 0,
            "rated_count": 0,
        }
    )

    for item in subject_progress:

        subject = item["subject"]

        year = subject.year_level

        if year not in (1, 2, 3, 4):
            year = 0

        group = groups[year]

        group["subject_count"] += 1

        group["mapping_count"] += item["required"]

        group["rated_count"] += item["rated"]

        if item["rated"] > 0:
            group["assessed_count"] += 1

        if (
            item["required"] > 0
            and item["rated"] == item["required"]
        ):
            group["complete_count"] += 1

    result = []

    years = [1, 2, 3, 4]

    if 0 in groups:
        years.append(0)

    for year in years:

        group = groups[year]

        result.append({
            "year": year,
            "label": (
                f"Year {year}"
                if year
                else "Unclassified"
            ),
            **group,
            "coverage": calculate_percentage(
                group["rated_count"],
                group["mapping_count"],
            ),
        })

    return result


def build_dashboard_overview(user):

    overview = {
        "profile_required": True,
        "program": None,
        "curriculum": None,
        "subject_count": 0,
        "assessed_subject_count": 0,
        "complete_subject_count": 0,
        "assessment_count": 0,
        "completed_count": 0,
        "coverage": 0,
        "mapping_count": 0,
        "rated_mapping_count": 0,
        "affected_count": 0,
        "insufficient_count": 0,
        "review_count": 0,
        "high_priority_count": 0,
        "year_progress": [],
        "affected_subjects": [],
        "review_tasks": [],
        "recent_assessments": [],
        "next_subjects": [],
        "next_action": "profile",
    }

    if (
        not user.is_authenticated
        or not user.is_active
        or user.role != "student"
    ):
        return overview

    readiness = build_consolidated_readiness(user)

    overview["profile_required"] = readiness[
        "profile_required"
    ]

    if readiness["profile_required"]:
        return overview

    program = readiness["program"]

    overview["program"] = program

    overview["curriculum"] = get_curriculum_summary(
        program.code
    )

    plan = build_review_plan(
        user,
        readiness=readiness,
    )

    overview["subject_count"] = readiness[
        "subject_count"
    ]

    overview["assessed_subject_count"] = readiness[
        "assessed_subject_count"
    ]

    overview["coverage"] = readiness["coverage"]

    overview["mapping_count"] = readiness[
        "mapping_count"
    ]

    overview["rated_mapping_count"] = readiness[
        "rated_mapping_count"
    ]

    overview["affected_count"] = readiness[
        "affected_count"
    ]

    overview["insufficient_count"] = readiness[
        "insufficient_count"
    ]

    overview["review_count"] = plan[
        "task_count"
    ]

    overview["high_priority_count"] = plan[
        "high_count"
    ]

    progress = readiness["subject_progress"]

    overview["complete_subject_count"] = sum(
        item["required"] > 0
        and item["rated"] == item["required"]
        for item in progress
    )

    overview["year_progress"] = build_year_progress(
        progress
    )

    overview["affected_subjects"] = [
        item
        for item in readiness["results"]
        if item["affected"]
    ][:5]

    overview["review_tasks"] = plan["tasks"][:3]

    assessments = AssessmentSession.objects.filter(
        user=user
    )

    overview["assessment_count"] = assessments.count()

    completed = assessments.filter(
        completed_at__isnull=False
    )

    overview["completed_count"] = completed.count()

    overview["recent_assessments"] = list(
        completed.order_by(
            "-completed_at",
            "-pk",
        )[:5]
    )

    available = [
        item
        for item in progress
        if (
            item["required"] > 0
            and item["rated"] < item["required"]
        )
    ]

    available.sort(
        key=lambda item: (
            item["rated"] == 0,
            item["subject"].year_level or 99,
            item["subject"].semester or 99,
            item["subject"].code,
        )
    )

    overview["next_subjects"] = available[:4]

    if not readiness["rated_mapping_count"]:
        overview["next_action"] = "assessment"

    elif plan["high_count"]:
        overview["next_action"] = "review"

    elif available:
        overview["next_action"] = "continue"

    elif plan["task_count"]:
        overview["next_action"] = "review"

    else:
        overview["next_action"] = "readiness"

    return overview
