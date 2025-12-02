from django.db.models.signals import post_save
from django.dispatch import receiver
import logging
import stripe
from subscription.views import update_or_create_subscription_record
from .models import CustomUser
from profiles.models import Profile

logger = logging.getLogger(__name__)


@receiver(post_save, sender=CustomUser)
def assign_employer_profile_to_employee(sender, instance, created, **kwargs):
    """
    After saving a non-employer user (is_employer=False), attempt to assign an
    employer_profile based on the company associated with the user's profile.
    """
    # Do nothing if this is an employer or an employer_profile is already set.
    if instance.is_employer or instance.employer_profile is not None:
        return

    try:
        profile = Profile.objects.get(user=instance)
        if profile.company:
            instance.employer_profile = profile.company
            instance.save(update_fields=["employer_profile"])
            logger.info(f"Employer profile assigned for user {instance.id}")
        else:
            logger.warning(
                f"Profile for user {instance.id} exists but has no company assigned."
            )
    except Profile.DoesNotExist:
        logger.warning(f"No profile found for user {instance.id}")


def sync_stripe_subscription(user):
    """
    Synchronizes the local subscription record with the active Stripe subscription
    for the company associated with the given user.
    """
    if not user.company_profile.stripe_customer_id:
        return

    subscriptions = stripe.Subscription.list(
        customer=user.company_profile.stripe_customer_id
    )["data"]

    if subscriptions:
        update_or_create_subscription_record(user, subscriptions[0])
