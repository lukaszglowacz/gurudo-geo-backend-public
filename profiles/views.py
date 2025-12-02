from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
    ListAPIView,
)
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from .models import Profile
from .serializers import ProfileSerializer
from worksession.serializers import WorkSessionSerializer
from worksession.models import WorkSession
from accounts.models import CustomUser
from subscription.stripe_service import sync_user_quantity_to_stripe
from .utils import get_total_active_user_count


class ProfileList(ListCreateAPIView):
    """
    List all profiles visible for the authenticated user or
    create a new profile.

    - Employers see all profiles within their company.
    - Regular users see only their own profile.
    """

    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_employer:
            company_code = user.company_profile.company_code
            return Profile.objects.filter(company__company_code=company_code)
        return Profile.objects.filter(user=user)


class ProfileDetail(RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a single profile.

    - Employers can access profiles within their company.
    - Regular users can only access their own profile.
    """

    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_employer:
            company_code = user.company_profile.company_code
            return Profile.objects.filter(company__company_code=company_code)
        return Profile.objects.filter(user=user)


class ProfileWorkSessionsView(ListAPIView):
    """
    Returns all work sessions related to the authenticated user's profile.
    """

    serializer_class = WorkSessionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user_profile = get_object_or_404(Profile, user=self.request.user)
        return WorkSession.objects.filter(profile=user_profile)


class ActiveProfileCountView(APIView):
    """
    Returns the total number of active users (employer + active employees)
    for the authenticated employer's company.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        if not user.is_employer:
            return Response(
                {"detail": "You are not allowed to perform this action."},
                status=status.HTTP_403_FORBIDDEN,
            )

        company = user.company_profile
        total_active_user_count = get_total_active_user_count(company, user)

        return Response(
            {
                "total_active_user_count": total_active_user_count,
            }
        )


class EmployeeActivationView(APIView):
    """
    Activates an employee account using email and a one-time activation code.

    - Expects: email, activation_code in the request body.
    - Marks the user as active and clears the activation code on the profile.
    - Triggers Stripe user quantity sync for the employer.
    """

    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")
        code = request.data.get("activation_code")

        if not email or not code:
            return Response(
                {"detail": "Email and activation code are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            user = CustomUser.objects.get(email=email, is_active=False)
            profile = user.profile

            if profile.activation_code != code:
                return Response(
                    {"detail": "Invalid activation code."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Activate user
            user.is_active = True
            user.save()

            # Clear activation code on profile
            profile.activation_code = None
            profile.save()

            # Sync Stripe subscription quantity for the employer
            if profile.company and profile.company.user:
                employer = profile.company.user
                sync_user_quantity_to_stripe(employer)

            return Response(
                {"detail": "The account has been activated."},
                status=status.HTTP_200_OK,
            )

        except CustomUser.DoesNotExist:
            return Response(
                {
                    "detail": "User not found or the account is already active.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        except Profile.DoesNotExist:
            return Response(
                {"detail": "Profile not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
