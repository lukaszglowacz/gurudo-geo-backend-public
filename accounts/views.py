from rest_framework import generics, status, serializers
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework_simplejwt.tokens import AccessToken, TokenError, RefreshToken
import logging
import stripe
from django.db import transaction
import base64
import json
import time

from .serializers import (
    EmployeeRegistrationSerializer,
    CompanyRegistrationSerializer,
    ResendActivationSerializer,
)
from .models import CustomUser
from .utils import send_code_email
from subscription.stripe_service import sync_user_quantity_to_stripe
from .signals import sync_stripe_subscription
from profiles.utils import send_employee_activation_email
from profiles.models import Profile
from rest_framework.decorators import api_view, permission_classes
from accounts.integration.klaviyo import add_user_to_main_list

stripe.api_key = settings.STRIPE_SECRET_KEY
logger = logging.getLogger(__name__)


class EmployeeRegistrationView(generics.CreateAPIView):
    """
    Handles registration of employees linked to an existing company account.
    """

    queryset = CustomUser.objects.all()
    serializer_class = EmployeeRegistrationSerializer
    permission_classes = [AllowAny]

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                user = serializer.save()
                logger.info(f"[EMPLOYEE REGISTER] New employee registered: {user.email}")
                send_employee_activation_email(user)
        except Exception:
            logger.exception(
                "[EMPLOYEE REGISTER] Error during employee registration and email sending"
            )
            raise serializers.ValidationError(
                {"detail": "Registration failed. Please try again."}
            )


class CompanyRegistrationView(generics.CreateAPIView):
    """
    Handles registration of company (employer) accounts and creation of
    corresponding Stripe customer and Checkout Session.
    """

    serializer_class = CompanyRegistrationSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                user, activation_link, checkout_url = serializer.save()
                serializer.instance = user
                # Send activation code email to employer
                send_code_email(user)
        except Exception:
            logger.exception(
                "[COMPANY REGISTER] Error during company registration and email sending"
            )
            return Response(
                {"detail": "Registration failed. Please try again."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "message": "Registration completed successfully.",
                "activation_link": activation_link,
                "checkout_url": checkout_url,
            },
            status=status.HTTP_201_CREATED,
            headers=self.get_success_headers(serializer.data),
        )


class UserDeleteView(generics.DestroyAPIView):
    """
    Deletes the currently authenticated user. For employers, also removes
    the associated company profile and Stripe customer.
    """

    queryset = CustomUser.objects.all()
    permission_classes = [IsAuthenticated]

    def delete(self, request, *args, **kwargs):
        user = self.request.user
        logger.info(f"[DELETE] Deleting user: {user.email} (ID: {user.id})")

        try:
            # Employer account deletion flow
            if user.is_employer:
                if hasattr(user, "company_profile"):
                    stripe_customer_id = user.company_profile.stripe_customer_id
                    if stripe_customer_id:
                        try:
                            stripe.Customer.delete(stripe_customer_id)
                            logger.info(
                                f"[DELETE] Stripe customer {stripe_customer_id} deleted."
                            )
                        except stripe.error.StripeError:
                            logger.exception(
                                f"[DELETE] Failed to delete Stripe customer {stripe_customer_id}"
                            )
                            return Response(
                                {"detail": "Failed to delete Stripe customer."},
                                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            )

                    # Deleting the company profile cascades to employees if configured.
                    user.company_profile.delete()

                # After removing company_profile relations, delete the user itself.
                user.delete()

                # Extra safety: sync subscription state after deletion.
                sync_stripe_subscription(user)

            # Employee account deletion flow
            else:
                employer_user = None
                if hasattr(user, "profile") and user.profile.company:
                    employer_user = user.profile.company.user

                # Delete the user, cascading to the related profile.
                user.delete()

                # Sync employer's subscription quantity after employee removal.
                if employer_user:
                    sync_user_quantity_to_stripe(employer_user)

            return Response({"success": True}, status=status.HTTP_200_OK)

        except Exception:
            logger.exception("[DELETE] Unexpected error during user deletion")
            return Response(
                {"detail": "Internal server error."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class ActivateAccountView(APIView):
    """
    Activates a user account based on a JWT activation token.
    """

    permission_classes = [AllowAny]

    def get(self, request, token, format=None):
        logger.info(f"[ACTIVATION] Received activation request with token: {token}")
        try:
            access_token = AccessToken(token)
            user_id = access_token["user_id"]
            user = get_object_or_404(CustomUser, id=user_id)

            if user.is_active:
                return Response(
                    {"detail": "This account is already activated."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            user.is_active = True
            user.save()
            logger.info(f"[ACTIVATION] User {user.email} activated.")

            if user.is_employer:
                sync_stripe_subscription(user)
                sync_user_quantity_to_stripe(user)

            # Sync Stripe subscription quantity if the user belongs to a company
            if (
                hasattr(user, "profile")
                and user.profile.company
                and user.profile.company.user
            ):
                employer = user.profile.company.user
                sync_user_quantity_to_stripe(employer)

            return Response(
                {"detail": "The account has been activated."},
                status=status.HTTP_200_OK,
            )

        except TokenError:
            logger.warning(f"[ACTIVATION] Invalid token: {token}")
            return Response(
                {"detail": "Invalid activation link."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception:
            logger.exception("[ACTIVATION] Error during activation")
            return Response(
                {"detail": "Something went wrong during activation."},
                status=status.HTTP_400_BAD_REQUEST,
            )


class VerifyCompanyCodeView(APIView):
    """
    Verifies the activation code for an employer and starts the subscription flow.
    """

    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")
        code = request.data.get("company_code")

        try:
            user = CustomUser.objects.get(
                email=email, is_employer=True, is_active=False
            )
            company = user.company_profile

            if company.company_code != code:
                return Response(
                    {"detail": "Incorrect code. Please try again."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            user.is_active = True
            user.save()

            # Add employer to the mailing list (Klaviyo) only after activation
            try:
                add_user_to_main_list(email=email)
            except Exception as e:
                logger.warning(
                    f"[Klaviyo] Failed to add {email} to the main list: {e}"
                )

            refresh = RefreshToken.for_user(user)
            access_token = str(refresh.access_token)

            payload = {
                "accessToken": str(refresh.access_token),
                "refreshToken": str(refresh),
                "userId": user.id,
                "isEmployer": user.is_employer,
                "expiresAt": int(time.time())
                + settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds(),
            }

            if hasattr(user, "company_profile"):
                payload["profileId"] = user.company_profile.id

            encoded_payload = base64.urlsafe_b64encode(
                json.dumps(payload).encode()
            ).decode()

            success_url = (
                f"{settings.FRONTEND_URL}/subscription"
                f"?session_id={{CHECKOUT_SESSION_ID}}"
                f"&token={access_token}"
                f"&data={encoded_payload}"
            )

            logger.info(f"[VERIFY CODE] Success URL: {success_url}")
            logger.debug(f"[VERIFY CODE] Encoded payload: {encoded_payload}")
            logger.debug(f"[VERIFY CODE] Access token: {access_token}")
            logger.debug(f"[VERIFY CODE] Payload: {json.dumps(payload, indent=2)}")

            # Create a Stripe Checkout Session for the employer.
            session = stripe.checkout.Session.create(
                customer=company.stripe_customer_id,
                payment_method_types=["card"],
                mode="subscription",
                line_items=[{"price": settings.STRIPE_TIRED_PRICE_ID, "quantity": 1}],
                subscription_data={
                    "trial_period_days": settings.TRIAL_DAYS,
                    "metadata": {
                        "user_id": user.id,
                        "company_code": company.company_code,
                    },
                },
                success_url=success_url,
                cancel_url=settings.FRONTEND_URL + "/subscription/cancel",
                locale="sv",  # Keep Swedish locale for Stripe UI if that's intended.
                client_reference_id=user.id,
                automatic_tax={"enabled": True},
                allow_promotion_codes=True,
            )

            return Response({"checkout_url": session.url})

        except CustomUser.DoesNotExist:
            return Response(
                {"detail": "The account does not exist or is already active."},
                status=status.HTTP_404_NOT_FOUND,
            )


class EmployerDeleteEmployeeView(APIView):
    """
    Allows an employer to delete one of their employees and syncs Stripe
    subscription quantity afterwards.
    """

    permission_classes = [IsAuthenticated]

    def delete(self, request, user_id):
        employer = request.user
        if not employer.is_employer:
            return Response(
                {"detail": "Only employers can delete employees."},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            # Find employee profile belonging to this employer's company
            profile = Profile.objects.get(user__id=user_id, company__user=employer)
            user = profile.user

            # Deleting the user will also delete the related profile.
            user.delete()

            # Update subscription quantity in Stripe
            sync_user_quantity_to_stripe(employer)

            return Response({"success": True})
        except Profile.DoesNotExist:
            return Response(
                {"detail": "No such employee was found in your company."},
                status=status.HTTP_404_NOT_FOUND,
            )


class ResendActivationView(APIView):
    """
    Resends activation email either to an employer (code-based)
    or to an employee (standard activation link).
    """

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ResendActivationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]

        try:
            user = CustomUser.objects.get(email=email, is_active=False)

            if user.is_employer:
                send_code_email(user)
                logger.info(f"[RESEND] Employer activation code resent to {email}")
            else:
                send_employee_activation_email(user)
                logger.info(f"[RESEND] Employee activation email resent to {email}")

            return Response(
                {"message": "The activation code has been resent."},
                status=status.HTTP_200_OK,
            )

        except CustomUser.DoesNotExist:
            return Response(
                {"detail": "The account is already active or does not exist."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception:
            logger.exception("[RESEND] Unexpected error")
            return Response(
                {"detail": "Failed to send the activation code. Please try again."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


@api_view(["GET"])
@permission_classes([AllowAny])
def check_account_type(request):
    """
    Utility endpoint that checks whether an account is an employer or employee
    based on the provided email address.
    """
    email = request.query_params.get("email")
    if not email:
        return Response(
            {"detail": "Email is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        user = CustomUser.objects.get(email=email)
        return Response({"is_employer": user.is_employer})
    except CustomUser.DoesNotExist:
        return Response(
            {"detail": "User not found."},
            status=status.HTTP_404_NOT_FOUND,
        )
