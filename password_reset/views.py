from django.core.mail import EmailMultiAlternatives
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth import get_user_model
from django.template.loader import render_to_string
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes
from django.utils.html import strip_tags
from django.conf import settings

from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework import status
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication

import logging

from .serializers import PasswordResetSerializer, SetNewPasswordSerializer

logger = logging.getLogger(__name__)


class PasswordResetView(APIView):
    """
    Handles password reset requests.

    Accepts an email address, looks up the corresponding user and,
    if found, sends a password reset link to the frontend.
    """

    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        logger.info("Received password reset request")
        serializer = PasswordResetSerializer(data=request.data)

        if not serializer.is_valid():
            logger.error(f"Validation error: {serializer.errors}")
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            email = serializer.validated_data["email"]
            logger.info(f"Looking for user with email: {email}")
            User = get_user_model()
            user = User.objects.filter(email=email).first()

            if not user:
                logger.info(f"No user found with email: {email}")
                return Response(
                    {"email": ["Email address not found"]},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            logger.info(f"User found: {user.email}")

            # Generate reset token and link
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            reset_url = f"{settings.FRONTEND_URL}/reset-password/{uid}/{token}/"

            # Get company name if user is an employer with a company profile
            company_name = (
                getattr(user.company_profile, "company_name", "")
                if hasattr(user, "company_profile")
                else ""
            )

            # Prepare email context (HTML + plain text fallback)
            context = {
                "user": user,
                "reset_url": reset_url,
                "company_name": company_name,
            }

            html_message = render_to_string("password_reset_email.html", context)
            text_content = strip_tags(html_message)

            subject = "Reset your password"
            from_email = settings.DEFAULT_FROM_EMAIL
            recipient_list = [user.email]

            email_message = EmailMultiAlternatives(
                subject,
                text_content,
                from_email,
                recipient_list,
            )
            email_message.attach_alternative(html_message, "text/html")

            logger.info(f"Sending password reset email to {user.email}")
            email_message.send()
            logger.info("Password reset email sent successfully")

            return Response(
                {"message": "Password reset link has been sent."},
                status=status.HTTP_200_OK,
            )

        except Exception as e:
            logger.error(f"Error during password reset: {e}", exc_info=True)
            return Response(
                {"error": "An error occurred while processing the password reset."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class PasswordResetConfirmView(APIView):
    """
    Confirms a password reset request and sets a new password.

    The view validates the uid and token generated in PasswordResetView
    and, if valid, allows the user to set a new password.
    """

    serializer_class = SetNewPasswordSerializer
    permission_classes = [AllowAny]

    def post(self, request, uidb64, token, *args, **kwargs):
        try:
            uid = urlsafe_base64_decode(uidb64).decode()
            User = get_user_model()
            user = User.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist) as e:
            logger.error(
                f"Error decoding UID or finding user: {e}",
                exc_info=True,
            )
            return Response(
                {"error": "Invalid or expired reset link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not user or not default_token_generator.check_token(user, token):
            logger.error(
                f"Invalid token for password reset: UID={uidb64}, Token={token}"
            )
            return Response(
                {"error": "Invalid or expired reset link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            user.set_password(serializer.validated_data["password"])
            user.save()
            logger.info(f"Password reset successfully for user {user.email}")
            return Response(
                {"message": "Password has been reset successfully."},
                status=status.HTTP_200_OK,
            )

        logger.error(f"Validation error: {serializer.errors}")
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ChangePasswordView(APIView):
    """
    Allows an authenticated user to change their password by providing
    the current password and a new password.
    """

    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]

    def post(self, request, *args, **kwargs):
        user = request.user
        old_password = request.data.get("old_password")
        new_password = request.data.get("new_password")

        if not old_password or not new_password:
            logger.error("Old password or new password not provided")
            return Response(
                {"detail": "Old password and new password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not user.check_password(old_password):
            logger.warning(f"Incorrect old password for user {user.email}")
            return Response(
                {"old_password": ["Incorrect old password."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(new_password)
        user.save()
        logger.info(f"Password changed successfully for user {user.email}")
        return Response(
            {"detail": "Password changed successfully."},
            status=status.HTTP_200_OK,
        )
