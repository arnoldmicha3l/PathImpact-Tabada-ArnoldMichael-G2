
from django.contrib import messages
from django.db import transaction
from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import (
    require_safe,
    require_http_methods,
)

from accounts.access import student_required

from .eligibility import (
    get_assessment_eligibility,
    get_assessment_catalog,
)

from .forms import AssessmentForm

from .models import (
    AcademicProgram,
    AssessmentSession,
    AssessmentResponse,
    SubjectCompetency,
)

from .result_services import generate_assessment_results


# =========================================================
# 01 | ACCESS CONTROL
# =========================================================

def student_only(view):
    return never_cache(student_required(view))


def own(request):
    return AssessmentSession.objects.filter(
        user=request.user
    )


def lock_academic_catalog():

    list(
        AcademicProgram.objects
        .select_for_update()
        .order_by("pk")
        .values_list("pk", flat=True)
    )


# =========================================================
# 02 | ASSESSMENT HISTORY
# =========================================================

@student_only
@require_safe
def index(request):

    items = own(request).annotate(
        average_rating=Avg("responses__self_rating"),
        response_count=Count("responses"),
    ).order_by(
        "-started_at",
        "-pk",
    )

    return render(
        request,
        "assessments/index.html",
        {
            "items": items,
        },
    )


# =========================================================
# 03 | ASSESSMENT DETAILS
# =========================================================

@student_only
@require_safe
def detail(request, pk):

    attempt = get_object_or_404(
        own(request),
        pk=pk,
    )

    responses = list(
        attempt.responses.select_related(
            "subject_competency__competency",
            "subject_competency__subject",
        ).order_by(
            "subject_competency__subject__code",
            "subject_competency__competency__code",
        )
    )

    response_count = len(responses)

    average_rating = (
        sum(
            response.self_rating
            for response in responses
        ) / response_count
        if response_count
        else None
    )

    rating_distribution = [
        {
            "rating": rating,
            "count": sum(
                response.self_rating == rating
                for response in responses
            ),
        }
        for rating in range(1, 6)
    ]

    subjects = {
        response.subject_competency.subject_id:
        response.subject_competency.subject
        for response in responses
    }

    assessment_subject = (
        next(iter(subjects.values()))
        if len(subjects) == 1
        else None
    )

    return render(
        request,
        "assessments/detail.html",
        {
            "attempt": attempt,
            "responses": responses,
            "response_count": response_count,
            "average_rating": average_rating,
            "rating_distribution": rating_distribution,
            "assessment_subject": assessment_subject,
        },
    )


# =========================================================
# 04 | CREATE AND UPDATE ASSESSMENTS
# =========================================================

@student_only
@require_http_methods(["GET", "POST"])
@transaction.atomic
def edit(request, pk=None):

    queryset = own(request)

    if request.method == "POST":

        lock_academic_catalog()

        queryset = queryset.select_for_update()

    attempt = (
        get_object_or_404(
            queryset,
            pk=pk,
        )
        if pk is not None
        else None
    )

    ratings = (
        dict(
            attempt.responses.values_list(
                "subject_competency_id",
                "self_rating",
            )
        )
        if attempt
        else {}
    )

    eligibility = None

    # Preserve the original competency mappings
    # when editing historical assessments.

    if attempt is not None:

        catalog = (
            SubjectCompetency.objects
            .select_related(
                "competency",
                "subject",
                "subject__program",
            )
            .filter(pk__in=ratings)
        )

    else:

        # New assessments require an eligible
        # student academic profile.

        eligibility = get_assessment_eligibility(
            request.user
        )

        if not eligibility.allowed:

            return render(
                request,
                "assessments/assessment_unavailable.html",
                {
                    "eligibility": eligibility,
                },
                status=(
                    403
                    if request.method == "POST"
                    else 200
                ),
            )

        catalog = get_assessment_catalog(
            eligibility
        ).select_related(
            "subject__program"
        )

    # Lock competency mappings before saving.

    if request.method == "POST":

        catalog = catalog.select_for_update(
            of=("self",)
        ).order_by("pk")

    catalog = list(catalog)

    # Maintain consistent competency display order.

    catalog.sort(
        key=lambda mapping: (
            mapping.subject.code,
            mapping.competency.code,
            mapping.pk,
        )
    )

    subjects = {
        mapping.subject_id: mapping.subject
        for mapping in catalog
    }

    assessment_subject = (
        next(iter(subjects.values()))
        if len(subjects) == 1
        else None
    )

    competency_count = len(catalog)

    form = AssessmentForm(
        request.POST
        if request.method == "POST"
        else None,
        competencies=catalog,
        ratings=ratings,
    )

    if request.method == "POST" and form.is_valid():

        if attempt is None:

            attempt = AssessmentSession.objects.create(
                user=request.user,
                completed_at=timezone.now(),
            )

        else:

            attempt.responses.all().delete()

            if attempt.completed_at is None:

                attempt.completed_at = timezone.now()

                attempt.save(
                    update_fields=["completed_at"]
                )

        AssessmentResponse.objects.bulk_create(
            form.responses(attempt)
        )

        # Generate readiness and review recommendations
        # within the same database transaction.

        generate_assessment_results(
            user=request.user,
            assessment_id=attempt.pk,
        )

        messages.success(
            request,
            (
                "Self-assessment saved."
                if pk is None
                else "Self-assessment updated."
            ),
        )

        return redirect(
            "assessment_detail",
            pk=attempt.pk,
        )

    return render(
        request,
        "assessments/form.html",
        {
            "form": form,
            "attempt": attempt,
            "eligibility": eligibility,
            "assessment_subject": assessment_subject,
            "competency_count": competency_count,
        },
    )


# =========================================================
# 05 | DELETE ASSESSMENT
# =========================================================

@student_only
@require_http_methods(["GET", "POST"])
@transaction.atomic
def delete(request, pk):

    queryset = own(request)

    if request.method == "POST":

        lock_academic_catalog()

        queryset = queryset.select_for_update()

    attempt = get_object_or_404(
        queryset,
        pk=pk,
    )

    if request.method == "POST":

        attempt.delete()

        messages.success(
            request,
            "Self-assessment deleted successfully.",
        )

        return redirect(
            "assessment_index"
        )

    return render(
        request,
        "assessments/delete.html",
        {
            "attempt": attempt,
        },
    )
