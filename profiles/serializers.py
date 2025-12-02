from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from django.contrib.auth import authenticate
from django.utils.translation import gettext_lazy as _

from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView

from accounts.models import CustomUser
from subscription.models import Subscription
from .models import Profile

import logging

logger = logging.getLogger(__name__)


class ProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for the Profile model.

    Exposes user-related metadata, company data and timestamps,
    and provides a normalized full_name representation.
    """

    user_email = serializers.EmailField(source="user.email", read_only=True)
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    is_employer = serializers.BooleanField(
        source="user.is_employer",
        read_only=True,
    )
    full_name = serializers.SerializerMethodField()
    company_name = serializers.SerializerMethodField()
    company_code = serializers.SerializerMethodField()
    image = serializers.ImageField(required=False)
    created_at = serializers.DateTimeField(format="iso-8601", read_only=True)
    updated_at = serializers.DateTimeField(format="iso-8601", read_only=True)

    class Meta:
        model = Profile
        fields = [
            "id",
            "user_email",
            "user_id",
            "full_name",
            "first_name",
            "last_name",
            "personnummer",
            "company_name",
            "company_code",
            "created_at",
            "updated_at",
            "image",
            "is_employer",
        ]
        read_only_fields = ["user"]

    def get_full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}"

    def get_company_name(self, obj):
        if obj.company:
            return obj.company.company_name
        return None

    def get_company_code(self, obj):
        if obj.company:
            return obj.company.company_code
        return None

    def validate_personnummer(self, value):
        """
        Ensure the personal identity number is unique.
        """
        if self.instance and self.instance.personnummer == value:
            return value
        if Profile.objects.filter(personnummer=value).exists():
            raise serializers.ValidationError(
                "Personal identity number is already in use."
            )
        return value


class MyTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Custom JWT serializer that:
    - authenticates users by email and password,
    - checks account activation,
    - verifies employer subscription status,
    - returns additional user context (IDs, role).
    """

    def validate(self, attrs):
        email = attrs.get("email")
        password = attrs.get("password")

        logger.info(f"[JWT] Login attempt for {email}")

        try:
            user = CustomUser.objects.get(email=email)
        except CustomUser.DoesNotExist:
            # Email not found
            raise serializers.ValidationError(
                {"email": _("Email address not found.")}
            )

        if not user.is_active:
            # Account exists but is not activated
            raise AuthenticationFailed(
                _("This account is inactive. Please activate your account first.")
            )

        user = authenticate(username=email, password=password)

        if not user:
            # Wrong password
            raise serializers.ValidationError(
                {"password": _("Incorrect password.")}
            )

        # Additional checks for non-employer accounts (employees)
        if not user.is_employer:
            company = getattr(user.profile, "company", None)
            if not company or not hasattr(company, "user"):
                raise serializers.ValidationError(
                    {
                        "detail": _(
                            "No active subscription is associated with your employer."
                        )
                    }
                )

            try:
                sub = Subscription.objects.get(user=company.user)
                if not sub.is_active():
                    raise serializers.ValidationError(
                        {
                            "detail": _(
                                "Your employer's subscription is not active."
                            )
                        }
                    )
            except Subscription.DoesNotExist:
                raise serializers.ValidationError(
                    {
                        "detail": _(
                            "Your employer does not have an active subscription."
                        )
                    }
                )

        # Let the parent class build the standard token response
        data = super().validate(attrs)

        # Enrich token payload with extra user metadata
        data["user_id"] = user.id
        data["is_employer"] = user.is_employer

        if hasattr(user, "profile"):
            data["profile_id"] = user.profile.id
        elif hasattr(user, "company_profile"):
            data["company_profile_id"] = user.company_profile.id
        else:
            data["profile_id"] = None
            data["company_profile_id"] = None

        return data


class MyTokenObtainPairView(TokenObtainPairView):
    """
    Custom JWT obtain pair view using the extended serializer
    that adds user context and performs subscription checks.
    """

    serializer_class = MyTokenObtainPairSerializer
