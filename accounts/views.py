
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import (
    require_http_methods,
    require_safe,
)

from assessments.models import (
    AcademicProgram,
    AssessmentSession,
)

from .access import (
    active_account_required,
    student_required,
    administrator_required,
)

from .forms import (
    ProfileForm,
    RegistrationForm,
    StudentAcademicForm,
)

from .models import CustomUser, StudentProfile


def _student_context(user):

    from assessments.analysis_services import analyze_assessment
    from assessments.eligibility import get_assessment_eligibility

    assessments = AssessmentSession.objects.filter(
        user=user
    ).order_by("-started_at", "-pk")

    recent_assessments = list(assessments[:5])

    academic_profile = StudentProfile.objects.filter(
        user=user
    ).select_related("program").first()

    completed_assessments = assessments.filter(
        completed_at__isnull=False
    )

    latest_completed = completed_assessments.order_by(
        "-completed_at", "-pk"
    ).first()

    # PHASE 14G DASHBOARD ANALYSIS

    eligibility = get_assessment_eligibility(user)

    analysis = None
    analysis_error = False

    if latest_completed is not None:
        try:
            analysis = analyze_assessment(
                user=user,
                assessment_id=latest_completed.pk,
            )
        except ValueError:
            analysis_error = True

    return {
        "assessment_count": assessments.count(),
        "completed_count": completed_assessments.count(),

        "latest_assessment": (
            recent_assessments[0]
            if recent_assessments
            else None
        ),

        "recent_assessments": recent_assessments,
        "academic_profile": academic_profile,
        "latest_completed": latest_completed,
        "eligibility": eligibility,
        "analysis": analysis,
        "analysis_error": analysis_error,

        "priority_recommendations": (
            analysis["recommendations"][:3]
            if analysis
            else []
        ),
    }


def _lock_academic_catalog():
    list(
        AcademicProgram.objects.select_for_update()
        .order_by("pk")
        .values_list("pk", flat=True)
    )


@never_cache
@require_safe
def home(request):

    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    return redirect("accounts:login")


@never_cache
@sensitive_post_parameters("password1", "password2")
@require_http_methods(["GET", "POST"])
def register(request):

    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    if request.method == "POST":

        with transaction.atomic():

            _lock_academic_catalog()

            form = RegistrationForm(request.POST)

            if form.is_valid():

                username = form.cleaned_data["username"]
                email = form.cleaned_data["email"]

                try:

                    with transaction.atomic():
                        form.save()

                except IntegrityError as exc:

                    if getattr(
                        exc.__cause__,
                        "sqlstate",
                        None,
                    ) != "23505":
                        raise

                    username_taken = CustomUser.objects.filter(
                        username__iexact=username
                    ).exists()

                    email_taken = CustomUser.objects.filter(
                        email__iexact=email
                    ).exists()

                    if username_taken:
                        form.add_error(
                            "username",
                            "This username is already taken.",
                        )

                    if email_taken:
                        form.add_error(
                            "email",
                            "This email is already registered.",
                        )

                    if not username_taken and not email_taken:
                        raise

                else:

                    messages.success(
                        request,
                        "Your PathImpact account was created. "
                        "You can now sign in.",
                    )

                    return redirect("accounts:login")

    else:
        form = RegistrationForm()

    return render(
        request,
        "accounts/register.html",
        {"form": form},
    )


@never_cache
@active_account_required
@require_safe
def dashboard(request):

    if request.user.role == CustomUser.Role.STUDENT:
        return redirect("accounts:student_dashboard")

    if request.user.role == CustomUser.Role.ADMINISTRATOR:
        return redirect("accounts:administrator_dashboard")

    raise PermissionDenied


@never_cache
@student_required
@require_safe
def student_dashboard(request):

    context = {
        "page_title": "Dashboard",
        "description": (
            "Manage your competency self-assessments."
        ),
        "role_view": "student",
        **_student_context(request.user),
    }

    from .dashboard_overview import build_dashboard_overview

    context["dashboard_overview"] = build_dashboard_overview(request.user)

    return render(
        request,
        "accounts/dashboard.html",
        context,
    )


@never_cache
@administrator_required
@require_safe
def administrator_dashboard(request):

    return redirect(
        "accounts:administrator_dashboard"
    )


@never_cache
@active_account_required
@require_safe
def profile(request):

    academic_profile = None

    if request.user.role == CustomUser.Role.STUDENT:

        academic_profile = StudentProfile.objects.filter(
            user=request.user
        ).select_related("program").first()

    return render(
        request,
        "accounts/profile.html",
        {"academic_profile": academic_profile},
    )


@never_cache
@active_account_required
@require_http_methods(["GET", "POST"])
def edit_profile(request):

    academic_form = None

    if request.method == "POST":

        with transaction.atomic():

            _lock_academic_catalog()

            account = CustomUser.objects.select_for_update().get(
                pk=request.user.pk
            )

            if not account.is_active:
                raise PermissionDenied

            if account.role not in CustomUser.Role.values:
                raise PermissionDenied

            form = ProfileForm(
                request.POST,
                instance=account,
            )

            if account.role == CustomUser.Role.STUDENT:

                existing_profile = (
                    StudentProfile.objects
                    .select_for_update()
                    .filter(user=account)
                    .first()
                )

                academic_form = StudentAcademicForm(
                    request.POST,
                    instance=existing_profile,
                )

            personal_valid = form.is_valid()

            academic_valid = (
                academic_form.is_valid()
                if academic_form is not None
                else True
            )

            if personal_valid and academic_valid:

                updated_account = form.save(commit=False)
                email = form.cleaned_data["email"]

                try:

                    with transaction.atomic():

                        updated_account.save(
                            update_fields=[
                                "first_name",
                                "last_name",
                                "email",
                            ]
                        )

                        if academic_form is not None:

                            academic_profile = (
                                academic_form.save(commit=False)
                            )

                            academic_profile.user = account
                            academic_profile.full_clean()
                            academic_profile.save()

                except IntegrityError as exc:

                    if getattr(
                        exc.__cause__,
                        "sqlstate",
                        None,
                    ) != "23505":
                        raise

                    email_taken = CustomUser.objects.exclude(
                        pk=account.pk
                    ).filter(
                        email__iexact=email
                    ).exists()

                    if not email_taken:
                        raise

                    form.add_error(
                        "email",
                        "This email is already registered.",
                    )

                else:

                    messages.success(
                        request,
                        "Your profile was updated.",
                    )

                    return redirect("accounts:profile")

    else:

        form = ProfileForm(instance=request.user)

        if request.user.role == CustomUser.Role.STUDENT:

            existing_profile = StudentProfile.objects.filter(
                user=request.user
            ).first()

            academic_form = StudentAcademicForm(
                instance=existing_profile
            )

    return render(
        request,
        "accounts/edit_profile.html",
        {
            "form": form,
            "academic_form": academic_form,
        },
    )
