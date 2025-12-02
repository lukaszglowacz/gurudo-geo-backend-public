import stripe
import logging
from django.conf import settings
from profiles.utils import get_total_active_user_count
from subscription.models import Subscription

logger = logging.getLogger(__name__)
stripe.api_key = settings.STRIPE_SECRET_KEY


def sync_user_quantity_to_stripe(user):
    """
    Synchronizes the number of active users in the company (employer + active employees)
    with the Stripe subscription quantity.

    This ensures that billing on Stripe always reflects the correct number of users
    currently using the service under the employer's account.
    """

    # Skip sync for inactive users or non-employers (employees never own subscriptions)
    if not user.is_active or not user.is_employer:
        logger.info(f"[SYNC] Skipping {user.email} — inactive or not an employer.")
        return

    # Retrieve the subscription associated with the employer
    try:
        subscription = Subscription.objects.get(user=user)
    except Subscription.DoesNotExist:
        logger.warning(f"[SYNC] No subscription found for employer {user.email}.")
        return

    try:
        # Fetch the Stripe subscription object
        stripe_subscription = stripe.Subscription.retrieve(subscription.stripe_subscription_id)

        # Calculate the total number of active users (employer + active employees)
        company = user.company_profile
        total_users = get_total_active_user_count(company, user)

        # Each Stripe subscription has item-level quantities — get the first item ID
        item_id = stripe_subscription["items"]["data"][0]["id"]

        # Update the subscription quantity on Stripe
        stripe.SubscriptionItem.modify(item_id, quantity=total_users)

        logger.info(
            f"[SYNC] Updated Stripe quantity={total_users} for employer {user.email}."
        )

    except stripe.error.StripeError as e:
        # Stripe-related errors (API issues, permission issues, invalid IDs, etc.)
        logger.error(
            f"[SYNC] Stripe error while updating subscription for {user.email}: {e}",
            exc_info=True
        )

    except Exception as e:
        # Catch any unexpected errors to avoid interrupting application flow
        logger.exception(
            f"[SYNC] Unexpected error during synchronization for {user.email}: {e}"
        )
