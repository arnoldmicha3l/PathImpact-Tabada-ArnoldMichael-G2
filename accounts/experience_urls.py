from django.urls import path

from . import experience_views


urlpatterns = [
    path(
        "notifications/feed/",
        experience_views.notification_feed,
        name="notification_feed",
    ),
    path(
        "notifications/",
        experience_views.notifications,
        name="notifications",
    ),
    path(
        "notifications/<int:pk>/read/",
        experience_views.mark_notification_read,
        name="notification_read",
    ),
    path(
        "notifications/read-all/",
        experience_views.mark_all_notifications_read,
        name="notifications_read_all",
    ),
    path(
        "onboarding/update/",
        experience_views.update_onboarding,
        name="onboarding_update",
    ),
]
