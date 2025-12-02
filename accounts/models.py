from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from datetime import timedelta
from company_profiles.models import CompanyProfile


class CustomUserManager(BaseUserManager):
    """Manager responsible for creating regular users and superusers."""

    def create_user(self, email, password=None, **extra_fields):
        """
        Creates and returns a new user.

        Args:
            email (str): User's email address.
            password (str): Plain-text password.
            extra_fields (dict): Additional user fields.

        Raises:
            ValueError: If the email field is missing.
        """
        if not email:
            raise ValueError("Email is required.")

        email = self.normalize_email(email)
        extra_fields.setdefault("is_active", False)

        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save()
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """
        Creates and returns a new superuser with admin privileges.
        """
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        return self.create_user(email, password, **extra_fields)


class CustomUser(AbstractUser):
    """
    Custom user model using email as the unique identifier
    instead of a username.
    """

    username = None  # Remove default username field; use email instead.

    email = models.EmailField(
        _("email address"),
        unique=True,
        error_messages={
            "unique": _("This email is already in use. Please choose another one."),
        },
    )

    stripe_customer_id = models.CharField(max_length=255, blank=True, null=True)
    is_employer = models.BooleanField(default=False)
    is_active = models.BooleanField(  # Activated after email verification or webhook
        default=False
    )
    trial_end_date = models.DateTimeField(null=True, blank=True)

    employer_profile = models.ForeignKey(
        CompanyProfile,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="employees",
    )

    created_at = models.DateTimeField(default=timezone.now)

    objects = CustomUserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []  # No additional required fields for createsuperuser.

    def __str__(self):
        return self.email

    def is_trial_ending_soon(self):
        """
        Checks whether the user's trial period ends within 3 days.
        """
        if self.is_employer and self.trial_end_date:
            return self.trial_end_date - timezone.now() <= timedelta(days=3)
        return False

    def is_trial_ended(self):
        """
        Returns True if the employer's trial period has expired.
        """
        if self.is_employer and self.trial_end_date:
            return timezone.now() > self.trial_end_date
        return False

    def is_active_subscription(self):
        """
        Returns True if the employer has an active subscription
        or is still within the free trial period.

        Employees inherit access from their employer.
        """
        if self.is_employer:
            return (
                not self.is_trial_ended()
                or self.subscription_set.filter(active=True).exists()
            )
        return True
