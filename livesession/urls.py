from django.urls import path
from .views import (
    StartLiveSessionView,
    EndLiveSessionView,
    ActiveLiveSessionsView,
)

urlpatterns = [
    # Start a new live work session for an employee
    path(
        "start/",
        StartLiveSessionView.as_view(),
        name="start-live-session",
    ),

    # End an existing live session and convert it into a WorkSession record
    path(
        "end/<int:pk>/",
        EndLiveSessionView.as_view(),
        name="end-live-session",
    ),

    # Retrieve all currently active live sessions for the authenticated user
    path(
        "active/",
        ActiveLiveSessionsView.as_view(),
        name="active-live-sessions",
    ),
]
