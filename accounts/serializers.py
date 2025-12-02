from rest_framework import serializers
from django.core.validators import EmailValidator, RegexValidator
from django.contrib.auth.password_validation import validate_password
import random
from django.db import transaction
from .models import CustomUser
from profiles.models import Profile
from company_profiles.models import CompanyProfile
import stripe
from django.conf import settings
from django.core.exceptions import ValidationError
from accounts.utils import get_activation_token
import re

stripe.api_key = settings.STRIPE_SECRET_KEY


class UserSerializer(serializers.ModelSerializer):
    """Serializer for exposing basic user data."""

    class Meta:
        model = CustomUser
        fields = ["id", "email", "is_employer"]


class EmployeeRegistrationSerializer(serializers.ModelSerializer):
    """
    Serializer responsible for registering employees under an existing company.
    """

    email = serializers.CharField(required=True, validators=[EmailValidator()])
    password = serializers.CharField(write_only=True)
    first_name = serializers.CharField(write_only=True)
    last_name = serializers.CharField(write_only=True)
    personnummer = serializers.CharField(write_only=True)
    company_code = serializers.CharField(write_only=True)

    class Meta:
        model = CustomUser
        fields = (
            "email",
            "password",
            "first_name",
            "last_name",
            "personnummer",
            "company_code",
        )

    def validate_email(self, value):
        if CustomUser.objects.filter(email=value).exists():
            raise serializers.ValidationError("This email address is already in use.")
        return value

    def validate_password(self, value):
        if len(value) < 8:
            raise serializers.ValidationError("Password must be at least 8 characters.")
        validate_password(value)
        return value

    def validate_personnummer(self, value):
        regex = RegexValidator(
            regex=r"^\d{6}-\d{4}$",
            message="Format: YYMMDD-XXXX",
        )
        regex(value)
        if Profile.objects.filter(personnummer=value).exists():
            raise serializers.ValidationError(
                "This personal identity number is already in use."
            )
        return value

    def validate_company_code(self, value):
        if not CompanyProfile.objects.filter(company_code=value).exists():
            raise serializers.ValidationError("Invalid company code.")
        return value

    def validate(self, attrs):
        # Normalize first and last name capitalization.
        attrs["first_name"] = attrs["first_name"].capitalize()
        attrs["last_name"] = attrs["last_name"].capitalize()
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        """
        Creates a user account and links it to an existing company profile.
        """
        company_code = validated_data.pop("company_code")
        email = validated_data.pop("email")
        password = validated_data.pop("password")

        user = CustomUser(email=email)
        user.set_password(password)
        user.save()

        company = CompanyProfile.objects.get(company_code=company_code)

        Profile.objects.create(
            user=user,
            company=company,
            first_name=validated_data["first_name"],
            last_name=validated_data["last_name"],
            personnummer=validated_data["personnummer"],
        )

        user.employer_profile = company
        user.save()

        return user


class CompanyRegistrationSerializer(serializers.ModelSerializer):
    """
    Serializer responsible for registering a company (employer) account.
    """

    email = serializers.CharField(validators=[EmailValidator()])
    password = serializers.CharField(write_only=True)
    company_name = serializers.CharField(write_only=True)
    organisation_number = serializers.CharField(write_only=True)
    address = serializers.CharField(write_only=True)

    class Meta:
        model = CustomUser
        fields = (
            "email",
            "password",
            "company_name",
            "organisation_number",
            "address",
        )

    def validate_email(self, value):
        if CustomUser.objects.filter(email=value).exists():
            raise serializers.ValidationError("This email address is already in use.")
        return value

    def validate_password(self, value):
        if len(value) < 8:
            raise serializers.ValidationError("Password must be at least 8 characters.")
        validate_password(value)
        return value

    def validate_organisation_number(self, value):
        RegexValidator(
            regex=r"^\d{6}-\d{4}$",
            message="Format: XXXXXX-XXXX",
        )(value)
        if CompanyProfile.objects.filter(organisation_number=value).exists():
            raise serializers.ValidationError(
                "This organisation number is already in use."
            )
        return value

    def validate_address(self, value):
        """
        Validates the address format:
        Street Name Number, PostalCode City
        Example: Example Street 10, 123 45 Exampletown
        """
        RegexValidator(
            regex=r"^[A-Za-zÀ-ÖØ-öø-ÿ0-9\s\-\.,]+ [A-Za-z0-9\-]{1,10}, \d{3} \d{2} [A-Za-zÀ-ÖØ-öø-ÿ\s\-]+$",
            message="Enter address in the format: Street Name Number, Postal Code City",
        )(value)
        return value

    @transaction.atomic
    def create(self, validated_data):
        """
        Creates a new company user, company profile, and a Stripe customer
        with an associated Checkout Session for subscription onboarding.
        """
        email = validated_data["email"]
        password = validated_data["password"]
        company_name = validated_data["company_name"]
        organisation_number = validated_data["organisation_number"]
        address = validated_data["address"]

        company_code = str(random.randint(0, 99999)).zfill(5)

        # Create an inactive employer user.
        user = CustomUser.objects.create_user(
            email=email,
            password=password,
            is_employer=True,
            is_active=False,
        )

        # Create the associated CompanyProfile instance.
        company_profile = CompanyProfile.objects.create(
            user=user,
            company_name=company_name,
            organisation_number=organisation_number,
            address=address,
            company_code=company_code,
        )

        # Basic parsing of address for Stripe (line1, postal code, city).
        address_match = re.match(r"^(.+?) ?, ?(\d{3} \d{2}) (.+)$", address)
        if not address_match:
            line1, postal_code, city = address, "", ""
        else:
            line1, postal_code, city = address_match.groups()

        try:
            # Create a customer in Stripe.
            stripe_customer = stripe.Customer.create(
                email=email,
                name=company_name,
                address={
                    "line1": line1,
                    "postal_code": postal_code,
                    "city": city,
                    "country": "SE",
                },
                metadata={
                    "user_id": user.id,
                    "company_name": company_name,
                    "organisation_number": organisation_number,
                    "address": address,
                    "company_code": company_code,
                },
                invoice_settings={
                    "custom_fields": [
                        {"name": "Organisation number", "value": organisation_number}
                    ],
                    "footer": f"{company_name} - {address}",
                },
            )
            company_profile.stripe_customer_id = stripe_customer.id
            company_profile.save()
        except Exception as e:
            raise ValidationError(f"Stripe customer error: {e}")

        try:
            # Create a Stripe Checkout Session for subscription onboarding.
            checkout_session = stripe.checkout.Session.create(
                customer=stripe_customer.id,
                success_url=(
                    f"{settings.FRONTEND_URL}"
                    "/checkout/success?session_id={CHECKOUT_SESSION_ID}"
                ),
                cancel_url=f"{settings.FRONTEND_URL}/checkout/cancel",
                mode="subscription",
                line_items=[{"price": settings.STRIPE_TIRED_PRICE_ID, "quantity": 1}],
                subscription_data={
                    "trial_period_days": settings.TRIAL_DAYS,
                    "metadata": {"user_id": user.id, "company_code": company_code},
                },
                payment_method_types=["card"],
                locale="sv",
                client_reference_id=user.id,
                allow_promotion_codes=True,
            )
        except Exception as e:
            raise ValidationError(f"Stripe Checkout Session error: {e}")

        # Store the checkout session ID on the user for reference.
        user.checkout_session_id = checkout_session.id
        user.save()

        # Build activation link consumed by the frontend.
        activation_link = (
            f"{settings.FRONTEND_URL}/activate/{get_activation_token(user)}"
        )
        checkout_url = checkout_session.url

        return user, activation_link, checkout_url


class ResendActivationSerializer(serializers.Serializer):
    """Serializer for requesting a resend of the account activation email."""

    email = serializers.EmailField()
