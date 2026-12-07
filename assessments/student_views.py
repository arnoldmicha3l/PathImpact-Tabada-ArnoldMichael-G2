
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from accounts.access import student_required
from accounts.models import StudentProfile

from .analysis_rules import DISCLAIMER
from .curriculum_map import build_curriculum_map
from .analysis_services import analyze_assessment
from .result_services import get_saved_assessment_results

from .models import (
    Subject,
    SubjectPrerequisite,
    SubjectCompetency,
    AssessmentSession,
)


# =========================================================
# 01 | STUDENT WORKSPACE CONFIGURATION
# =========================================================

WORKSPACES = {
    "analyzer": {
        "title": "Path Impact Analyzer",
        "description": (
            "Identify competency gaps and their potential "
            "impact on succeeding academic subjects."
        ),
    },
    "readiness": {
        "title": "Readiness & Priority Results",
        "description": (
            "Understand your readiness levels and "
            "prioritized competency gaps."
        ),
    },
    "visualization": {
        "title": "Academic Path Visualization",
        "description": (
            "Explore prerequisite subjects, competencies "
            "and succeeding academic subjects."
        ),
    },
    "recommendations": {
        "title": "Review Recommendations",
        "description": (
            "Focus your review on competencies that "
            "require further strengthening."
        ),
    },
    "pathway": {
        "title": "My Academic Pathway",
        "description": (
            "Explore your academic curriculum, subject "
            "competencies and prerequisite relationships."
        ),
    },
}


# =========================================================
# 02 | STUDENT ACCESS CONTROL
# =========================================================

def student_workspace(view):

    return never_cache(
        student_required(view)
    )


# =========================================================
# 03 | ASSESSMENT SELECTION
# =========================================================

def select_assessment(request):

    assessments = (
        AssessmentSession.objects
        .filter(
            user=request.user,
            completed_at__isnull=False,
        )
        .order_by(
            "-completed_at",
            "-pk",
        )
    )

    selected = request.GET.get(
        "assessment",
        "",
    ).strip()

    if selected:

        if (
            not selected.isascii()
            or not selected.isdecimal()
            or len(selected) > 18
        ):

            raise Http404(
                "Assessment not found."
            )

        assessment = get_object_or_404(
            assessments,
            pk=int(selected),
        )

    else:

        assessment = assessments.first()

    return assessments, assessment


# =========================================================
# 04 | SHARED ANALYTICAL WORKSPACE
# =========================================================

def render_workspace(request, module):

    configuration = WORKSPACES[module]

    assessments, assessment = select_assessment(
        request
    )

    context = {
        "module": module,
        "heading": configuration["title"],
        "description": configuration["description"],
        "assessments": assessments,
        "assessment": assessment,
        "disclaimer": DISCLAIMER,
        "analysis": None,
        "saved_results": None,
        "analysis_error": False,
    }

    if assessment is not None:

        try:

            context["analysis"] = analyze_assessment(
                user=request.user,
                assessment_id=assessment.pk,
            )

            context["saved_results"] = (
                get_saved_assessment_results(
                    user=request.user,
                    assessment_id=assessment.pk,
                )
            )

        except ValueError:

            context["analysis_error"] = True

    if module == "visualization":
        context["curriculum_map"] = build_curriculum_map(
            request.user,
            assessment=assessment,
        )

    if module in ("analyzer", "readiness"):
        from .consolidated_readiness import build_consolidated_readiness
        context["consolidated_readiness"] = build_consolidated_readiness(request.user)

    if module == "recommendations":
        from .review_plan import build_review_plan
        context["review_plan"] = build_review_plan(request.user)

    return render(
        request,
        "assessments/analysis_workspace.html",
        context,
    )


# =========================================================
# 05 | PATH IMPACT ANALYZER
# =========================================================

@student_workspace
@require_safe
def path_impact_analyzer(request):

    return render_workspace(
        request,
        "analyzer",
    )


# =========================================================
# 06 | READINESS AND PRIORITY RESULTS
# =========================================================

@student_workspace
@require_safe
def readiness_results(request):

    return render_workspace(
        request,
        "readiness",
    )


# =========================================================
# 07 | ACADEMIC PATH VISUALIZATION
# =========================================================

@student_workspace
@require_safe
def academic_visualization(request):

    return render_workspace(
        request,
        "visualization",
    )


# =========================================================
# 08 | REVIEW RECOMMENDATIONS
# =========================================================

@student_workspace
@require_safe
def review_recommendations(request):

    return render_workspace(
        request,
        "recommendations",
    )


# =========================================================
# 09 | ACADEMIC PATHWAY
# =========================================================

@student_workspace
@require_safe
def academic_pathway(request):

    profile = (
        StudentProfile.objects
        .select_related("program")
        .filter(user=request.user)
        .first()
    )

    program = (
        profile.program
        if profile is not None
        else None
    )

    subjects = Subject.objects.none()

    relationships = (
        SubjectPrerequisite.objects.none()
    )

    mapping_count = 0

    if program is not None:

        subjects = (
            Subject.objects
            .select_related("program")
            .filter(program=program)
            .exclude(code="DB-FND")
            .order_by(
                "year_level",
                "semester",
                "code",
            )
        )

        relationships = (
            SubjectPrerequisite.objects
            .filter(
                prerequisite__program=program,
                successor__program=program,
            )
            .exclude(
                prerequisite__code="DB-FND"
            )
            .exclude(
                successor__code="DB-FND"
            )
            .select_related(
                "prerequisite",
                "successor",
            )
            .order_by(
                "prerequisite__code",
                "successor__code",
            )
        )

        mapping_count = (
            SubjectCompetency.objects
            .filter(
                subject__in=subjects
            )
            .count()
        )

    subject_records = list(subjects)

    grouped_subjects = {}

    unclassified_subjects = []

    for subject in subject_records:

        if subject.year_level not in (1, 2, 3, 4):

            unclassified_subjects.append(
                subject
            )

        else:

            grouped_subjects.setdefault(
                subject.year_level,
                [],
            ).append(subject)

    year_groups = []

    for year, label in Subject.YearLevel.choices:

        records = grouped_subjects.get(
            year,
            [],
        )

        if records:

            year_groups.append({
                "year": year,
                "label": label,
                "subjects": records,
            })

    configuration = WORKSPACES["pathway"]

    context = {
        "module": "pathway",
        "heading": configuration["title"],
        "description": configuration["description"],
        "profile": profile,
        "profile_required": (
            profile is None
            or program is None
        ),
        "program": program,
        "subjects": subject_records,
        "subject_count": len(subject_records),
        "relationships": relationships,
        "relationship_count": relationships.count(),
        "mapping_count": mapping_count,
        "year_groups": year_groups,
        "unclassified_subjects": unclassified_subjects,
        "disclaimer": DISCLAIMER,
    }

    context["curriculum_map"] = build_curriculum_map(
        request.user,
    )

    return render(
        request,
        "assessments/academic_workspace.html",
        context,
    )
