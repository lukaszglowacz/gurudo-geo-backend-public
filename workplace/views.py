from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from workplace.models import Workplace
from worksession.models import WorkSession
from .serializers import WorkplaceSerializer
from livesession.models import LiveSession
from rest_framework.exceptions import PermissionDenied


class WorkplaceListCreateView(generics.ListCreateAPIView):
    serializer_class = WorkplaceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Return workplaces based on the user's role:
        # - Employer → workplaces belonging to their company
        # - Employee → workplaces of their company
        # - Others → no workplaces
        user = self.request.user
        if user.is_employer:
            return Workplace.objects.filter(company__user=user).order_by("street")
        elif hasattr(user, "profile") and user.profile.company:
            return Workplace.objects.filter(company=user.profile.company).order_by("street")
        return Workplace.objects.none()

    def perform_create(self, serializer):
        print(f"Data to be saved: {self.request.data}")  # Log incoming request data
        # Only employers are allowed to create workplaces
        if self.request.user.is_employer:
            serializer.save(company=self.request.user.company_profile)
        else:
            raise PermissionDenied("You do not have permission to add workplaces.")


class WorkplaceDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = WorkplaceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Retrieve workplace data depending on user role:
        # Employers → only their own company workplaces
        # Employees → workplaces belonging to their employer
        # Others → no access
        user = self.request.user
        print(f"User: {user}, is_employer: {user.is_employer}")  # Log user information
        if user.is_employer:
            queryset = Workplace.objects.filter(company__user=user)
        elif hasattr(user, "profile") and user.profile.company:
            queryset = Workplace.objects.filter(company=user.profile.company)
        else:
            queryset = Workplace.objects.none()
        print(f"Queryset returned: {queryset}")  # Log queryset details
        return queryset

    def destroy(self, request, *args, **kwargs):
        # Override destroy to prevent deleting workplaces currently in use
        instance = self.get_object()
        print(f"Attempting to delete workplace: {instance}")  # Log delete attempt

        # Check if any live sessions are currently active for this workplace
        active_sessions = LiveSession.objects.filter(
            workplace=instance, status="Trwa"
        ).exists()

        if active_sessions:
            # Prevent deletion if employees are currently working there
            print(f"Workplace {instance.id} is in use, cannot delete.")  # Log denial
            return Response(
                {"detail": "Cannot delete, workplace in use. Try again later"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        print(f"Deleting workplace {instance.id}...")  # Log deletion process
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def perform_destroy(self, instance):
        # Before deleting the workplace, store workplace data on related WorkSessions
        # so past work history does not lose address information
        print(f"Performing destroy for workplace: {instance}")  # Log destroy action

        work_sessions = WorkSession.objects.filter(workplace=instance)
        print(
            f"Found {work_sessions.count()} work sessions associated with this workplace."
        )  # Log number of sessions found

        # Update historical WorkSession records with workplace details
        for session in work_sessions:
            print(f"Updating work session {session.id} with workplace data.")  # Log update
            session.workplace_street = instance.street
            session.workplace_street_number = instance.street_number
            session.workplace_postal_code = instance.postal_code
            session.workplace_city = instance.city
            session.save()

        # Now safely delete the workplace
        instance.delete()
        print(f"Workplace {instance.id} deleted successfully.")  # Log deletion
