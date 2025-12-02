from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
import logging
from django.conf import settings
from .models import Profile
import random

logger = logging.getLogger(__name__)


def generate_activation_code() -> str:
    """
    Generate a random 6-digit activation code.
    """
    return str(random.randint(100000, 999999))


def send_employee_activation_email(user):
    """
    Sends an activation email containing a one-time activation code
    to the specified employee user.

    The activation code is stored in the user's Profile model.
    """
    if not hasattr(user, "profile"):
        logger.warning(f"[Activation Email] No profile found for user {user.email}")
        return

    profile = user.profile

    # Generate and save activation code
    activation_code = generate_activation_code()
    profile.activation_code = activation_code
    profile.save(update_fields=["activation_code"])

    # Template context
    context = {
        "first_name": profile.first_name,
        "activation_code": activation_code,
    }

    # Render the text-based email template
    try:
        text_content = render_to_string("employee_activation_email.txt", context)
    except Exception as e:
        logger.error(f"[Activation Email] Template rendering error: {e}")
        return

    # Prepare the email
    email_message = EmailMultiAlternatives(
        subject="Din aktiveringskod till Gurudo",
        body=text_content,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )

    # Attempt to send the email
    try:
        email_message.send()
        logger.info(f"[Activation Email] Activation email sent to {user.email}")
    except Exception as e:
        logger.error(f"[Activation Email] Failed to send email to {user.email}: {e}")


def get_total_active_user_count(company, employer_user) -> int:
    """
    Returns the total number of *active* users inside a company,
    including both active employees and the employer.

    :param company: CompanyProfile instance
    :param employer_user: CustomUser instance representing the employer
    :return: int — total active users
    """
    active_employees = Profile.objects.filter(
        company=company,
        user__is_active=True,
    ).count()

    employer_active = int(employer_user.is_active)

    return active_employees + employer_active
