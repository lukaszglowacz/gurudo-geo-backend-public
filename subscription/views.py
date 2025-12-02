from django.conf import settings
from django.utils import timezone
from django.http import JsonResponse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
import stripe
import logging
from .models import Subscription
from .serializers import SubscriptionSerializer
from accounts.models import CustomUser
from stripe.error import InvalidRequestError
from .utils import (
    has_active_subscription,
    has_any_subscription,
    has_cancelled_with_ended_at,
)
from profiles.utils import get_total_active_user_count
from .stripe_service import sync_user_quantity_to_stripe
from rest_framework_simplejwt.tokens import RefreshToken
import time
import json
import base64
from rest_framework.permissions import AllowAny


logger = logging.getLogger(__name__)
stripe.api_key = settings.STRIPE_SECRET_KEY


def update_or_create_subscription_record(user, stripe_subscription):
    """
    Create or update a Subscription instance based on data returned from Stripe.

    This helper:
    - extracts timestamps from the Stripe subscription object,
    - converts them to timezone-aware datetimes,
    - updates local Subscription fields such as status, dates, and flags.
    """
    try:
        trial_end_timestamp = stripe_subscription.get("trial_end")
        trial_end_date = (
            timezone.datetime.fromtimestamp(trial_end_timestamp, timezone.utc)
            if trial_end_timestamp
            else None
        )

        start_ts = stripe_subscription.get("current_period_start")
        end_ts = stripe_subscription.get("current_period_end")

        start_date = (
            timezone.datetime.fromtimestamp(start_ts, timezone.utc)
            if start_ts
            else None
        )
        end_date = (
            timezone.datetime.fromtimestamp(end_ts, timezone.utc) if end_ts else None
        )

        status = stripe_subscription.get("status", "unknown")
        stripe_id = stripe_subscription.get("id")
        customer_id = stripe_subscription.get("customer")
        cancel_at_period_end = stripe_subscription.get("cancel_at_period_end", False)

        # Local "active" flag derived from Stripe status
        is_active = status in ["active", "trialing"]

        subscription, created = Subscription.objects.update_or_create(
            user=user,
            defaults={
                "stripe_subscription_id": stripe_id,
                "stripe_customer_id": customer_id,
                "status": status,
                "start_date": start_date,
                "end_date": end_date,
                "trial_end_date": trial_end_date,
                "active": is_active,
                "pending_cancel": cancel_at_period_end,
            },
        )

        logger.info(
            f"[Subscription] {'Created' if created else 'Updated'} subscription for user {user.email}"
        )
        logger.info(
            f"[Subscription] Status: {status}, Trial end: {trial_end_date}, "
            f"Pending cancel: {cancel_at_period_end}, Active: {is_active}"
        )

        return subscription

    except Exception as e:
        logger.exception(
            f"[Subscription] Failed to update/create subscription for {user.email}: {e}"
        )
        raise


class CreateCheckoutSessionView(APIView):
    """
    Creates a Stripe Checkout Session for an employer.

    Flow:
    - Ensure the user is an employer.
    - Ensure Stripe Customer exists (create if necessary).
    - Optionally restore a locally cancelled subscription in Stripe.
    - Calculate user quantity and attach metadata.
    - Generate a Checkout Session URL for the frontend.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user

        # Only employers are allowed to create a checkout session
        if not user.is_employer:
            return Response(
                {"detail": "Only employers can create a checkout session."}, status=403
            )

        company_profile = user.company_profile

        try:
            # 🧾 Create Stripe Customer if none exists yet
            if not company_profile.stripe_customer_id:
                customer = stripe.Customer.create(
                    email=user.email,
                    name=company_profile.name,
                    metadata={
                        "user_id": user.id,
                        "company_name": company_profile.name,
                        "organisation_number": company_profile.organisation_number,
                        "address": company_profile.address,
                        "company_code": company_profile.company_code,
                    },
                )
                company_profile.stripe_customer_id = customer.id
                company_profile.save()

            stripe_customer_id = company_profile.stripe_customer_id

            # 🔍 Check if there are any existing Stripe subscriptions for this customer
            existing_stripe_subs = stripe.Subscription.list(
                customer=stripe_customer_id, status="all", limit=1
            )["data"]
            is_first_subscription = len(existing_stripe_subs) == 0

            # 👀 Check if there is a locally stored cancelled subscription
            existing_local_sub = Subscription.objects.filter(
                user=user, status="canceled"
            ).first()

            if existing_local_sub:
                try:
                    stripe.Subscription.modify(
                        existing_local_sub.stripe_subscription_id,
                        cancel_at_period_end=False,
                    )
                    logger.info(
                        f"Odtworzono subskrypcję {existing_local_sub.stripe_subscription_id}"
                    )
                except Exception as e:
                    logger.warning(f"Nie udało się przywrócić subskrypcji: {e}")

            # 👥 Calculate current active user count (employer + active employees)
            quantity = get_total_active_user_count(company_profile, user)

            # 🛠️ Base subscription data sent to Stripe
            subscription_data = {
                "metadata": {
                    "user_id": user.id,
                    "company_code": company_profile.company_code,
                }
            }

            # First-time subscription gets a trial period
            if is_first_subscription:
                subscription_data["trial_period_days"] = 14

            # Generate JWT tokens to send back via redirect URL
            refresh = RefreshToken.for_user(user)
            access_token = str(refresh.access_token)

            payload = {
                "accessToken": str(refresh.access_token),
                "refreshToken": str(refresh),
                "userId": user.id,
                "isEmployer": user.is_employer,
                "expiresAt": int(time.time()) + settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds(),
            }

            # Attach appropriate profile identifier
            if hasattr(user, "profile"):
                payload["profileId"] = user.profile.id
            elif hasattr(user, "company_profile"):
                payload["profileId"] = user.company_profile.id

            logger.info("[Checkout] Payload to encode:")
            logger.info(json.dumps(payload, indent=2))

            encoded_payload = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()

            logger.info(f"[Checkout] Encoded payload: {encoded_payload}")
            logger.info(
                f"[Checkout] Success URL: "
                f"{settings.FRONTEND_URL}/subscription?"
                f"session_id={{CHECKOUT_SESSION_ID}}&token={access_token}&data={encoded_payload}"
            )

            # 🎟️ Create the Stripe Checkout Session
            session = stripe.checkout.Session.create(
                customer=stripe_customer_id,
                payment_method_types=["card"],
                mode="subscription",
                line_items=[
                    {"price": settings.STRIPE_TIRED_PRICE_ID, "quantity": quantity}
                ],
                subscription_data=subscription_data,
                success_url=(
                    f"{settings.FRONTEND_URL}/subscription"
                    f"?session_id={{CHECKOUT_SESSION_ID}}"
                    f"&token={access_token}"
                    f"&data={encoded_payload}"
                ),
                cancel_url=settings.FRONTEND_URL + "/login?checkout_cancelled=1",
                locale="sv",
                client_reference_id=user.id,
                automatic_tax={"enabled": True},
                allow_promotion_codes=True,
            )

            return JsonResponse({"url": session.url})

        except Exception as e:
            logger.exception("Error creating Stripe checkout session")
            return Response(
                {"detail": "Failed to create checkout session."}, status=500
            )


class VerifyCheckoutSessionView(APIView):
    """
    Verifies the result of a Stripe Checkout Session.

    - Retrieves the session and linked subscription from Stripe.
    - Maps the subscription to the correct user.
    - Updates or creates a local Subscription record.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, session_id):
        try:
            session = stripe.checkout.Session.retrieve(session_id)
            subscription = stripe.Subscription.retrieve(session.subscription)

            user_id = session.client_reference_id
            user = CustomUser.objects.get(id=user_id)

            update_or_create_subscription_record(user, subscription)

            return Response({"status": "success"})

        except CustomUser.DoesNotExist:
            logger.error(f"User not found with ID: {session.client_reference_id}")
            return Response({"detail": "User not found."}, status=404)

        except Exception as e:
            logger.error(f"Error verifying checkout session {session_id}: {e}")
            return Response({"detail": "Failed to verify session."}, status=500)


class SubscriptionDetailView(APIView):
    """
    Returns subscription details for the authenticated user, including:
    - local subscription data,
    - upcoming invoice info (if available),
    - Stripe user count (quantity for tiered pricing),
    - cancel_at time (if set).
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            subscription = Subscription.objects.get(user=request.user)
            serializer = SubscriptionSerializer(subscription)
            data = serializer.data

            # Try fetching upcoming invoice details from Stripe
            try:
                invoice = stripe.Invoice.upcoming(
                    customer=subscription.stripe_customer_id
                )
                data["invoice"] = {
                    "status": invoice.get("status"),
                    "amount_due": invoice.get("amount_due"),
                    "next_payment_attempt": invoice.get("next_payment_attempt"),
                    "hosted_invoice_url": invoice.get("hosted_invoice_url"),
                }
            except InvalidRequestError:
                # No upcoming invoice or invalid request
                data["invoice"] = None

            # Fetch subscription from Stripe to get user count and cancel_at
            try:
                stripe_sub = stripe.Subscription.retrieve(
                    subscription.stripe_subscription_id
                )
                items = stripe_sub.get("items", {}).get("data", [])

                # Add cancel_at to response for frontend visibility
                data["cancel_at"] = stripe_sub.get("cancel_at")

                tiered_quantity = 0
                for item in items:
                    if item["price"]["id"] == settings.STRIPE_TIRED_PRICE_ID:
                        tiered_quantity = item["quantity"]
                        break

                data["stripe_user_count"] = {"total": tiered_quantity}

            except Exception:
                logger.exception("Could not retrieve Stripe user count")
                data["stripe_user_count"] = None

            return Response(data)

        except Subscription.DoesNotExist:
            return Response({"detail": "Subscription not found."}, status=404)


class StripeWebhookView(APIView):
    """
    Stripe webhook endpoint.

    Handles:
    - checkout.session.completed: creates/updates local Subscription.
    - invoice.upcoming: can be used to sync user quantity before billing.
    """

    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        payload = request.body
        sig_header = request.META.get("HTTP_STRIPE_SIGNATURE")

        # Verify Stripe signature and construct event
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
            )
        except (ValueError, stripe.error.SignatureVerificationError):
            return Response(status=400)

        event_type = event["type"]
        data = event["data"]["object"]

        # Handle completed checkout session
        if event_type == "checkout.session.completed":
            session = data
            user_id = session.get("client_reference_id")

            try:
                user = CustomUser.objects.get(id=user_id)
                subscription = stripe.Subscription.retrieve(session["subscription"])
                update_or_create_subscription_record(user, subscription)
                logger.info(f"[WEBHOOK] checkout.session.completed processed for {user.email}")
            except CustomUser.DoesNotExist:
                logger.warning(
                    f"[WEBHOOK] checkout.session.completed: User with ID {user_id} not found. Possibly deleted."
                )
            except Exception as e:
                logger.exception(f"[WEBHOOK] Unexpected error: {e}")

        # ✅ invoice.upcoming — can be used to pre-sync usage before invoice is finalized
        elif event_type == "invoice.upcoming":
            subscription_id = data.get("subscription")
            if subscription_id:
                try:
                    stripe_subscription = stripe.Subscription.retrieve(subscription_id)
                    user_id = int(stripe_subscription["metadata"].get("user_id"))
                    user = CustomUser.objects.get(id=user_id)
                    logger.info(
                        f"[WEBHOOK] Syncing usage for invoice.upcoming for user {user.email} (sub: {subscription_id})"
                    )

                    # At the moment only logging, sync can be added if needed
                except Exception as e:
                    logger.exception(
                        f"[Stripe] Failed to sync extra users during invoice.upcoming: {e}"
                    )

        return Response(status=200)


class CreateCustomerPortalSessionView(APIView):
    """
    Creates a Stripe Billing Portal session for employers so they can
    manage billing details, invoices, and payment methods directly in Stripe.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        if not user.is_employer:
            return Response(
                {"detail": "Only employers can access the customer portal."}, status=403
            )

        company_profile = user.company_profile
        if not company_profile.stripe_customer_id:
            return Response({"detail": "No Stripe customer ID found."}, status=400)

        try:
            session = stripe.billing_portal.Session.create(
                customer=company_profile.stripe_customer_id,
                return_url=settings.FRONTEND_URL + "/subscription",
            )
            return Response({"url": session.url})
        except Exception:
            logger.exception("Failed to create Stripe customer portal session.")
            return Response(
                {"detail": "Could not create customer portal session."}, status=500
            )


class SyncSubscriptionView(APIView):
    """
    Triggers a manual synchronization of subscription data between Stripe and
    the local database, including user quantity sync.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user

        if not user.is_employer:
            return Response(
                {"detail": "Only employers can sync subscriptions."}, status=403
            )

        try:
            stripe_customer_id = user.company_profile.stripe_customer_id
            if not stripe_customer_id:
                return Response({"detail": "No Stripe customer ID found."}, status=400)

            # Get latest subscription from Stripe
            stripe_subs = stripe.Subscription.list(
                customer=stripe_customer_id, status="all", limit=1
            )["data"]
            if not stripe_subs:
                return Response({"detail": "No Stripe subscription found."}, status=404)

            subscription = stripe_subs[0]
            update_or_create_subscription_record(user, subscription)

            # ✅ Sync user quantity with Stripe
            sync_user_quantity_to_stripe(user)

            return Response({"status": "success"})

        except Exception as e:
            logger.exception(f"Failed to sync subscription: {e}")
            return Response({"detail": "Subscription sync failed."}, status=500)


class SubscriptionStatusView(APIView):
    """
    Returns compact subscription status info for the authenticated user:
    - whether any subscription exists,
    - whether it's currently active,
    - whether it has been cancelled and has an end date.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        print(f"Sprawdzam subskrypcję dla: {user.email}")
        has_sub = has_any_subscription(user)
        is_active = has_active_subscription(user)
        cancelled_with_end_date = has_cancelled_with_ended_at(user)
        print(
            f"has_sub: {has_sub}, is_active: {is_active}, cancelled_with_end_date: {cancelled_with_end_date}"
        )
        return Response(
            {
                "subscription_active": is_active,
                "has_subscription": has_sub,
                "cancelled": cancelled_with_end_date,
            }
        )
