from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase, APIClient
from django.contrib.auth import get_user_model
from profiles.models import Profile
from workplace.models import Workplace
from worksession.models import WorkSession
from .models import LiveSession


class LiveSessionAPITests(APITestCase):
    """
    Test suite for validating the live session workflow:
    starting a session, ending a session, and retrieving
    active live sessions for the authenticated user.
    """

    def setUp(self):
        # Create a regular employee user
        self.user_model = get_user_model()
        self.user = self.user_model.objects.create_user(
            email="testuser@example.com",
            password="Testpassword123!",
            is_employer=False,
        )

        # Create profile linked to the user
        self.profile = Profile.objects.create(
            user=self.user,
            first_name="John",
            last_name="Doe",
            personnummer="900101-1234",
        )

        # Create a workplace
        self.workplace = Workplace.objects.create(
            street="Main",
            street_number="123",
            postal_code="123 45",
            city="Sample City",
        )

        # Authenticate test client
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_start_live_session(self):
        """
        Ensure an employee can successfully start a live session.
        """
        url = reverse("start-live-session")  # Update if your URL name differs
        data = {
            "profile": self.profile.id,
            "workplace": self.workplace.id,
        }

        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(LiveSession.objects.count(), 1)
        self.assertEqual(LiveSession.objects.get().status, "Active")

    def test_end_live_session(self):
        """
        Ending a live session should remove it and create a WorkSession entry instead.
        """
        live_session = LiveSession.objects.create(
            user=self.user,
            profile=self.profile,
            workplace=self.workplace,
            status="Active",
        )

        url = reverse("end-live-session", args=[live_session.id])  # Update if needed
        response = self.client.patch(url, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # LiveSession should be deleted
        self.assertEqual(LiveSession.objects.count(), 0)

        # WorkSession should be created
        self.assertEqual(WorkSession.objects.count(), 1)
        self.assertEqual(WorkSession.objects.get().profile, self.profile)

    def test_active_live_sessions(self):
        """
        Fetch all active live sessions for the authenticated user.
        """
        LiveSession.objects.create(
            user=self.user,
            profile=self.profile,
            workplace=self.workplace,
            status="Active",
        )

        url = reverse("active-live-sessions")  # Update if necessary
        response = self.client.get(url, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
