from collections import defaultdict

from .consolidated_readiness import build_consolidated_readiness


PRIORITY_LABELS = {
    "high": "High priority",
    "medium": "Medium priority",
    "low": "Low priority",
}


def classify_priority(score):
    if score >= 9:
        return "high"

    if score >= 5:
        return "medium"

    return "low"


def build_review_plan(user, *, readiness=None):

    if readiness is None:
        readiness = build_consolidated_readiness(user)

    result = {
        "program": readiness["program"],
        "profile_required": readiness["profile_required"],
        "coverage": readiness["coverage"],
        "rated_mapping_count": readiness["rated_mapping_count"],
        "task_count": 0,
        "high_count": 0,
        "medium_count": 0,
        "low_count": 0,
        "affected_count": 0,
        "source_count": 0,
        "tasks": [],
        "groups": [],
        "sources": [],
        "targets": [],
    }

    if readiness["profile_required"]:
        return result

    grouped = {}
    sources = {}
    targets = {}

    for recommendation in readiness["recommendations"]:

        source = recommendation["source"]
        competency = recommendation["competency"]
        target = recommendation["subject"]

        rating = recommendation["rating"]
        relevance = recommendation["relevance"]
        score = recommendation["priority_score"]

        if rating not in (1, 2, 3):
            continue

        if relevance not in (1, 2, 3):
            continue

        key = (
            source.pk,
            competency.pk,
        )

        sources[source.pk] = source
        targets[target.pk] = target

        if key not in grouped:

            grouped[key] = {
                "id": f"{source.pk}-{competency.pk}",
                "source": source,
                "competency": competency,
                "rating": rating,
                "priority_score": score,
                "relevance": relevance,
                "assessment_id": recommendation["assessment_id"],
                "targets": [],
                "target_ids": set(),
            }

        task = grouped[key]

        task["priority_score"] = max(
            task["priority_score"],
            score,
        )

        task["relevance"] = max(
            task["relevance"],
            relevance,
        )

        if target.pk not in task["target_ids"]:

            task["targets"].append({
                "subject": target,
                "relevance": relevance,
                "priority_score": score,
            })

            task["target_ids"].add(target.pk)

    tasks = list(grouped.values())

    for task in tasks:

        task["priority"] = classify_priority(
            task["priority_score"]
        )

        task["priority_label"] = PRIORITY_LABELS[
            task["priority"]
        ]

        task["target_count"] = len(
            task["targets"]
        )

        task["targets"].sort(
            key=lambda item: (
                -item["priority_score"],
                item["subject"].code,
            )
        )

        task["target_ids"] = sorted(
            task["target_ids"]
        )

        task["review_steps"] = [
            "Review the competency concepts using your course materials.",
            "Practice an exercise that applies the competency.",
            "Check your understanding and identify remaining difficulties.",
            "Reassess the source subject when you are ready.",
        ]

        result[
            task["priority"] + "_count"
        ] += 1

    tasks.sort(
        key=lambda task: (
            -task["priority_score"],
            -task["target_count"],
            task["source"].code,
            task["competency"].code,
        )
    )

    for rank, task in enumerate(
        tasks,
        start=1,
    ):
        task["rank"] = rank

    tasks_by_subject = defaultdict(list)

    for task in tasks:

        tasks_by_subject[
            task["source"].pk
        ].append(task)

    groups = []

    for source_id, subject_tasks in tasks_by_subject.items():

        groups.append({
            "subject": sources[source_id],
            "task_count": len(subject_tasks),
            "high_count": sum(
                task["priority"] == "high"
                for task in subject_tasks
            ),
            "maximum_priority": max(
                task["priority_score"]
                for task in subject_tasks
            ),
            "tasks": subject_tasks,
        })

    groups.sort(
        key=lambda group: (
            -group["maximum_priority"],
            -group["high_count"],
            group["subject"].code,
        )
    )

    result["tasks"] = tasks
    result["groups"] = groups
    result["task_count"] = len(tasks)
    result["affected_count"] = len(targets)
    result["source_count"] = len(sources)

    result["sources"] = sorted(
        sources.values(),
        key=lambda subject: subject.code,
    )

    result["targets"] = sorted(
        targets.values(),
        key=lambda subject: subject.code,
    )

    return result
