from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from rest_framework_simplejwt.tokens import RefreshToken
import logging
from datetime import timedelta

logger = logging.getLogger(__name__)


def get_activation_token(user):
    """
    Generates a 24-hour JWT access token used for account activation.
    """
    refresh = RefreshToken.for_user(user)
    access_token = refresh.access_token
    access_token.set_exp(lifetime=timedelta(hours=24))
    return str(access_token)


def send_code_email(user):
    """
    Sends an activation code email to an employer.

    The email includes:
    - company name
    - activation code
    - user's email address
    """
    if not user.is_employer or not hasattr(user, "company_profile"):
        return

    company = user.company_profile
    code = company.company_code

    context = {
        "company_name": company.company_name,
        "activation_code": code,
        "email": user.email,
    }

    # Render plain-text email template
    try:
        text_content = render_to_string("activation_code_email.txt", context)
    except Exception as e:
        logger.error(f"Template error in activation_code_email.txt: {e}")
        return

    email_message = EmailMultiAlternatives(
        subject="Your Gurudo activation code",
        body=text_content,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )

    # Attempt to send email
    try:
        email_message.send()
        logger.info(f"Activation code sent to {user.email}")
    except Exception as e:
        logger.error(
            f"Failed to send activation code email to {user.email}: {e}",
            exc_info=True,
        )
