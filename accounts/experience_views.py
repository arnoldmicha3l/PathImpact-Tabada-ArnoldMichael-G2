from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe
from django.views.decorators.csrf import csrf_protect

from .experience_models import StudentNotification, StudentOnboarding
from .experience_services import (
    is_active_student,
    synchronize_student_experience,
)


def student_experience_required(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not is_active_student(request.user):
            raise PermissionDenied

        return view(request, *args, **kwargs)

    return never_cache(login_required(wrapped))


def safe_return(request):
    destination = request.POST.get("next", "")

    if (
        destination.startswith("/")
        and not destination.startswith("//")
        and url_has_allowed_host_and_scheme(
            destination,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        )
    ):
        return redirect(destination)

    return redirect("accounts:notifications")


@student_experience_required
@require_safe
def notifications(request):
    synchronize_student_experience(request.user)

    queryset = StudentNotification.objects.filter(
        user=request.user
    )

    selected_filter = request.GET.get("status", "all")

    if selected_filter == "unread":
        queryset = queryset.filter(read_at__isnull=True)
    elif selected_filter == "read":
        queryset = queryset.filter(read_at__isnull=False)
    else:
        selected_filter = "all"

    page = Paginator(queryset, 20).get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "accounts/notifications.html",
        {
            "notification_page": page,
            "selected_filter": selected_filter,
        },
    )


@student_experience_required
@require_POST
@csrf_protect
def mark_notification_read(request, pk):
    notification = get_object_or_404(
        StudentNotification,
        pk=pk,
        user=request.user,
    )

    StudentNotification.objects.filter(
        pk=notification.pk,
        user=request.user,
        read_at__isnull=True,
    ).update(read_at=timezone.now())

    if request.POST.get("open") == "1":
        destination = notification.destination

        if (
            destination.startswith("/")
            and not destination.startswith("//")
            and url_has_allowed_host_and_scheme(
                destination,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            )
        ):
            return redirect(destination)

    return safe_return(request)


@student_experience_required
@require_POST
@csrf_protect
def mark_all_notifications_read(request):
    StudentNotification.objects.filter(
        user=request.user,
        read_at__isnull=True,
    ).update(read_at=timezone.now())

    if request.headers.get("Accept") == "application/json":
        return JsonResponse({"success": True})

    return safe_return(request)


@student_experience_required
@require_POST
@csrf_protect
def update_onboarding(request):
    action = request.POST.get("action")

    if action not in {"complete", "skip"}:
        return JsonResponse(
            {"error": "Invalid onboarding action."},
            status=400,
        )

    onboarding, _ = StudentOnboarding.objects.get_or_create(
        user=request.user
    )

    now = timezone.now()

    if action == "complete":
        StudentOnboarding.objects.filter(
            pk=onboarding.pk,
            completed_at__isnull=True,
        ).update(
            completed_at=now,
            updated_at=now,
        )
    else:
        StudentOnboarding.objects.filter(
            pk=onboarding.pk,
            skipped_at__isnull=True,
            completed_at__isnull=True,
        ).update(
            skipped_at=now,
            updated_at=now,
        )

    return JsonResponse({
        "success": True,
        "action": action,
    })

# PATHIMPACT UX15F
@student_experience_required
@require_safe
def notification_feed(request):
    from django.urls import reverse
    from django.utils.timesince import timesince

    queryset = StudentNotification.objects.filter(
        user=request.user
    )

    items = [
        {
            "id": item.pk,
            "kind": item.kind,
            "title": item.title,
            "message": item.message,
            "is_read": item.is_read,
            "time": timesince(item.created_at) + " ago",
            "read_url": reverse(
                "accounts:notification_read",
                args=[item.pk],
            ),
        }
        for item in queryset[:10]
    ]

    return JsonResponse({
        "notifications": items,
        "unread_count": queryset.filter(
            read_at__isnull=True
        ).count(),
    })
