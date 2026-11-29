import csv

from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_safe

from .administrator_views import administrator_only
from .academic_management import build_academic_management


def filter_catalog(request, catalog):

    query = request.GET.get(
        "q",
        "",
    ).strip()[:150]

    selected_program = request.GET.get(
        "program",
        "",
    )

    status = request.GET.get(
        "status",
        "",
    )

    category = request.GET.get(
        "category",
        "",
    )

    rows = catalog["programs"]

    issues = catalog["issues"]

    if selected_program:

        rows = [
            row
            for row in rows
            if str(row["program"].pk) == selected_program
        ]

    if status in (
        "configured",
        "review",
        "empty",
    ):

        rows = [
            row
            for row in rows
            if row["status"] == status
        ]

    if query:

        normalized = query.casefold()

        rows = [
            row
            for row in rows
            if normalized in (
                row["program"].code
                + " "
                + row["program"].name
            ).casefold()
        ]

    allowed_ids = {
        row["program"].pk
        for row in rows
    }

    issues = [
        issue
        for issue in issues
        if issue["program_id"] in allowed_ids
    ]

    if category in (
        "subject",
        "mapping",
        "prerequisite",
        "impact",
    ):

        issues = [
            issue
            for issue in issues
            if issue["category"] == category
        ]

    return {
        "rows": rows,
        "issues": issues,
        "query": query,
        "selected_program": selected_program,
        "selected_status": status,
        "selected_category": category,
    }


@administrator_only
@require_safe
def academic_management(request):

    catalog = build_academic_management()

    filtered = filter_catalog(
        request,
        catalog,
    )

    issue_page = Paginator(
        filtered["issues"],
        15,
    ).get_page(
        request.GET.get("page")
    )

    query_params = request.GET.copy()

    query_params.pop(
        "page",
        None,
    )

    context = {
        "page_title": "Academic management",
        "role_view": "administrator",
        "catalog": catalog,
        **filtered,
        "issue_page": issue_page,
        "filter_query": query_params.urlencode(),
        "visible_issue_count": len(
            filtered["issues"]
        ),
    }

    return render(
        request,
        "accounts/academic_management.html",
        context,
    )


def safe_csv(value):

    text = str(
        value if value is not None else ""
    )

    stripped = text.lstrip()

    if (
        stripped.startswith(
            ("=", "+", "-", "@")
        )
        or text.startswith(
            ("\t", "\r", "\n")
        )
    ):

        return "'" + text

    return text


@administrator_only
@require_safe
def academic_management_export(request):

    catalog = build_academic_management()

    filtered = filter_catalog(
        request,
        catalog,
    )

    response = HttpResponse(
        content_type="text/csv; charset=utf-8"
    )

    response["Content-Disposition"] = (
        'attachment; filename="'
        'PathImpact_Academic_Catalog.csv"'
    )

    response.write("\ufeff")

    writer = csv.writer(response)

    writer.writerow([
        "Program Code",
        "Program Name",
        "Catalog Subjects",
        "Mapped Subjects",
        "Unmapped Subjects",
        "Competency Mappings",
        "Prerequisite Relationships",
        "Configured Relationships",
        "Valid Competency Impacts",
        "Subject Mapping Coverage (%)",
        "Relationship Coverage (%)",
        "Possible Impact Coverage (%)",
        "Unclassified Subjects",
        "Configuration Issues",
        "Configuration Status",
    ])

    for row in filtered["rows"]:

        writer.writerow([
            safe_csv(row["program"].code),
            safe_csv(row["program"].name),
            row["subject_count"],
            row["mapped_count"],
            row["unmapped_count"],
            row["mapping_count"],
            row["relationship_count"],
            row["configured_relationship_count"],
            row["valid_impact_count"],
            row["mapping_coverage"],
            row["relationship_coverage"],
            row["impact_coverage"],
            row["unclassified_count"],
            row["issue_count"],
            row["status"],
        ])

    return response
