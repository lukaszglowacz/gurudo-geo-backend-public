from django.urls import path
from .views import (
    SubscriptionDetailView,
    CreateCheckoutSessionView,
    VerifyCheckoutSessionView,
    StripeWebhookView,
    CreateCustomerPortalSessionView,
    SyncSubscriptionView,
    SubscriptionStatusView
)

urlpatterns = [
    # Returns subscription details for the authenticated employer
    path('details/', SubscriptionDetailView.as_view(), name='subscription-details'),

    # Creates a Stripe Checkout Session for purchasing the subscription
    path('create-checkout-session/', CreateCheckoutSessionView.as_view(), name='create-checkout-session'),

    # Verifies whether a completed Stripe Checkout Session was paid successfully
    path('verify-checkout-session/<str:session_id>/', VerifyCheckoutSessionView.as_view(), name='verify-checkout-session'),

    # Generates a Stripe Customer Portal link (billing portal)
    path('create-customer-portal-session/', CreateCustomerPortalSessionView.as_view(), name='create_customer_portal'),

    # Endpoint for receiving Stripe webhook events
    path('webhook/', StripeWebhookView.as_view(), name='stripe-webhook'),

    # Manually sync subscription data with Stripe (quantity, status)
    path('sync/', SyncSubscriptionView.as_view(), name='sync-subscription'),

    # Returns current subscription status (active, past_due, trialing, etc.)
    path("status/", SubscriptionStatusView.as_view(), name="subscription-status"),
]
