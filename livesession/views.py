# livesession/views.py

from django.utils import timezone
from django.db import transaction
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .models import LiveSession
from worksession.models import WorkSession
from .serializers import LiveSessionSerializer


class StartLiveSessionView(generics.CreateAPIView):
    """
    Starts a new live work session for the authenticated user.

    The session is created with status "Active" and is associated
    with the selected profile and workplace.
    """

    queryset = LiveSession.objects.all()
    serializer_class = LiveSessionSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        # Explicitly set initial status for newly started sessions
        serializer.save(
            user=self.request.user,
            status="Active",
        )


class EndLiveSessionView(generics.UpdateAPIView):
    """
    Ends an existing live session and converts it into a historical WorkSession.

    The LiveSession is closed by setting the end time and status,
    creating a corresponding WorkSession entry, and then deleting
    the original live session record.
    """

    queryset = LiveSession.objects.all()
    serializer_class = LiveSessionSerializer
    permission_classes = [IsAuthenticated]

    def perform_update(self, serializer):
        with transaction.atomic():
            session = serializer.instance
            session.end_time = timezone.now()
            session.status = "Ended"

            # Optional notes passed when ending the live session
            notes = self.request.data.get("notes", "")
            session.notes = notes
            session.save()

            # Create a persisted work session from the live session data
            WorkSession.objects.create(
                profile=session.profile,
                workplace=session.workplace,
                start_time=session.start_time,
                end_time=session.end_time,
                notes=notes,
            )

            # Remove the live session once it has been converted
            session.delete()


class ActiveLiveSessionsView(generics.ListAPIView):
    """
    Returns all currently active live sessions for the authenticated user's profile.
    """

    serializer_class = LiveSessionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Assumes a one-to-one relation between user and profile
        profile = self.request.user.profile
        return (
            LiveSession.objects.filter(status="Active", profile=profile)
            .order_by("-start_time")
        )
