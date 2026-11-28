
from django.urls import path

from . import views
from . import student_views


urlpatterns = [

    # =====================================================
    # EXISTING ASSESSMENT MANAGEMENT
    # =====================================================

    path(
        "",
        views.index,
        name="assessment_index",
    ),

    path(
        "new/",
        views.edit,
        name="assessment_create",
    ),

    # =====================================================
    # ACADEMIC WORKSPACE
    # =====================================================

    path(
        "academic-pathway/",
        student_views.academic_pathway,
        name="academic_pathway",
    ),

    path(
        "path-impact/",
        student_views.path_impact_analyzer,
        name="path_impact_analyzer",
    ),

    path(
        "readiness/",
        student_views.readiness_results,
        name="readiness_results",
    ),

    path(
        "academic-visualization/",
        student_views.academic_visualization,
        name="academic_visualization",
    ),

    path(
        "recommendations/",
        student_views.review_recommendations,
        name="review_recommendations",
    ),

    # =====================================================
    # EXISTING ASSESSMENT RECORDS
    # =====================================================

    path(
        "<int:pk>/",
        views.detail,
        name="assessment_detail",
    ),

    path(
        "<int:pk>/edit/",
        views.edit,
        name="assessment_edit",
    ),

    path(
        "<int:pk>/delete/",
        views.delete,
        name="assessment_delete",
    ),

]
