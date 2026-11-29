from collections import defaultdict

from assessments.models import (
    AcademicProgram,
    Subject,
    Competency,
    SubjectCompetency,
    SubjectPrerequisite,
    CompetencyImpact,
)

from assessments.curriculum_structure import (
    get_curriculum_summary,
)


LEGACY_CODES = frozenset({"DB-FND"})


def percentage(numerator, denominator):
    if not denominator:
        return 0

    return round(
        numerator / denominator * 100,
        1,
    )


def build_academic_management():

    programs = list(
        AcademicProgram.objects.order_by(
            "code",
            "pk",
        )
    )

    subjects = list(
        Subject.objects.select_related(
            "program"
        ).exclude(
            code__in=LEGACY_CODES
        ).order_by(
            "program__code",
            "year_level",
            "semester",
            "code",
        )
    )

    subject_ids = {
        subject.pk
        for subject in subjects
    }

    mappings = list(
        SubjectCompetency.objects.filter(
            subject_id__in=subject_ids
        ).select_related(
            "competency",
        )
    )

    relationships = list(
        SubjectPrerequisite.objects.filter(
            prerequisite_id__in=subject_ids,
            successor_id__in=subject_ids,
        ).select_related(
            "prerequisite",
            "successor",
        )
    )

    impacts = list(
        CompetencyImpact.objects.filter(
            prerequisite_id__in=[
                item.pk
                for item in relationships
            ]
        ).select_related(
            "subject_competency",
        )
    )

    subjects_by_program = defaultdict(list)
    mappings_by_subject = defaultdict(set)
    relationships_by_program = defaultdict(list)
    impacts_by_relationship = defaultdict(set)

    issues = []

    for subject in subjects:

        subjects_by_program[
            subject.program_id
        ].append(subject)

    for mapping in mappings:

        mappings_by_subject[
            mapping.subject_id
        ].add(mapping.pk)

    relationship_index = {
        relationship.pk: relationship
        for relationship in relationships
    }

    for relationship in relationships:

        source = relationship.prerequisite
        target = relationship.successor

        if source.program_id != target.program_id:

            issues.append({
                "program_id": source.program_id,
                "category": "prerequisite",
                "severity": "error",
                "code": source.code,
                "title": "Cross-program prerequisite",
                "description": (
                    f"{source.code} is linked to "
                    f"{target.code} in another program."
                ),
                "route": "accounts:prerequisite_edit",
                "record_id": relationship.pk,
            })

            continue

        relationships_by_program[
            source.program_id
        ].append(relationship)

    for impact in impacts:

        relationship = relationship_index[
            impact.prerequisite_id
        ]

        mapping = impact.subject_competency

        if (
            mapping.subject_id
            != relationship.prerequisite_id
            or impact.relevance not in (1, 2, 3)
        ):

            issues.append({
                "program_id": (
                    relationship.prerequisite.program_id
                ),
                "category": "impact",
                "severity": "error",
                "code": relationship.prerequisite.code,
                "title": "Invalid competency impact",
                "description": (
                    "Review the source competency mapping "
                    "and relevance configuration."
                ),
                "route": "accounts:impact_edit",
                "record_id": impact.pk,
            })

            continue

        impacts_by_relationship[
            relationship.pk
        ].add(mapping.pk)

    rows = []

    for program in programs:

        program_subjects = subjects_by_program[
            program.pk
        ]

        program_relationships = relationships_by_program[
            program.pk
        ]

        mapped_count = 0
        mapping_count = 0
        unclassified_count = 0
        configured_relationship_count = 0
        possible_impact_count = 0
        valid_impact_count = 0

        years = {
            year: {
                "year": year,
                "subject_count": 0,
                "mapped_count": 0,
            }
            for year in (1, 2, 3, 4)
        }

        for subject in program_subjects:

            count = len(
                mappings_by_subject[subject.pk]
            )

            mapping_count += count

            if count:
                mapped_count += 1

            else:

                issues.append({
                    "program_id": program.pk,
                    "category": "mapping",
                    "severity": "review",
                    "code": subject.code,
                    "title": "No competency mappings",
                    "description": subject.name,
                    "route": "accounts:mapping_create",
                    "record_id": None,
                })

            if subject.year_level in years:

                year = years[subject.year_level]

                year["subject_count"] += 1

                if count:
                    year["mapped_count"] += 1

            else:

                unclassified_count += 1

                issues.append({
                    "program_id": program.pk,
                    "category": "subject",
                    "severity": "review",
                    "code": subject.code,
                    "title": "Unclassified year level",
                    "description": subject.name,
                    "route": "accounts:subject_edit",
                    "record_id": subject.pk,
                })

        for relationship in program_relationships:

            expected = mappings_by_subject[
                relationship.prerequisite_id
            ]

            configured = impacts_by_relationship[
                relationship.pk
            ]

            valid = expected.intersection(
                configured
            )

            possible_impact_count += len(expected)
            valid_impact_count += len(valid)

            if valid:

                configured_relationship_count += 1

            else:

                issues.append({
                    "program_id": program.pk,
                    "category": "impact",
                    "severity": "review",
                    "code": relationship.prerequisite.code,
                    "title": "No valid competency impacts",
                    "description": (
                        f"{relationship.prerequisite.code}"
                        f" -> {relationship.successor.code}"
                    ),
                    "route": "accounts:impact_create",
                    "record_id": None,
                })

        subject_count = len(program_subjects)

        relationship_count = len(
            program_relationships
        )

        program_issues = [
            issue
            for issue in issues
            if issue["program_id"] == program.pk
        ]

        if not subject_count:
            status = "empty"

        elif program_issues:
            status = "review"

        else:
            status = "configured"

        rows.append({
            "program": program,
            "curriculum": get_curriculum_summary(
                program.code
            ),
            "subject_count": subject_count,
            "mapped_count": mapped_count,
            "unmapped_count": (
                subject_count - mapped_count
            ),
            "mapping_count": mapping_count,
            "unclassified_count": unclassified_count,
            "relationship_count": relationship_count,
            "configured_relationship_count": (
                configured_relationship_count
            ),
            "valid_impact_count": valid_impact_count,
            "possible_impact_count": possible_impact_count,
            "mapping_coverage": percentage(
                mapped_count,
                subject_count,
            ),
            "relationship_coverage": percentage(
                configured_relationship_count,
                relationship_count,
            ),
            "impact_coverage": percentage(
                valid_impact_count,
                possible_impact_count,
            ),
            "issue_count": len(program_issues),
            "status": status,
            "years": list(years.values()),
        })

    issues.sort(
        key=lambda item: (
            item["severity"] != "error",
            item["program_id"],
            item["code"],
            item["category"],
            item["title"],
        )
    )

    return {
        "programs": rows,
        "issues": issues,
        "program_count": len(programs),
        "subject_count": len(subjects),
        "competency_count": Competency.objects.count(),
        "mapping_count": len(mappings),
        "relationship_count": len(relationships),
        "impact_count": len(impacts),
        "mapped_subject_count": sum(
            row["mapped_count"]
            for row in rows
        ),
        "issue_count": len(issues),
        "error_count": sum(
            issue["severity"] == "error"
            for issue in issues
        ),
    }
