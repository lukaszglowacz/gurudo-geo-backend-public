from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from unittest.mock import patch, MagicMock
from accounts.models import CustomUser
from company_profiles.models import CompanyProfile
from subscription.models import Subscription

import stripe
from datetime import timedelta
from django.utils import timezone


class SubscriptionTests(APITestCase):
    """
    Test suite covering subscription lifecycle functionality:
    - creating a Stripe Checkout session
    - verifying paid checkout sessions
    - retrieving subscription details
    - ensuring correct subscription behavior (trial, active, suspended, etc.)
    """

    def setUp(self):
        """
        Prepare base authenticated employer user + company.
        """
        self.user = CustomUser.objects.create_user(
            email="company@example.com",
            password="securepassword",
            is_employer=True
        )
        self.company = CompanyProfile.objects.create(
            user=self.user,
            company_name="Testbolaget",
            organisation_number="123456-7890",
            address="Martingalesgatan 37, 183 74 Täby",
            company_code="99999",
            stripe_customer_id="cus_test123"
        )
        self.client.force_authenticate(user=self.user)

    @patch('stripe.checkout.Session.create')
    def test_create_checkout_session(self, mock_checkout_create):
        """
        Ensures creating a Stripe checkout session works and returns session ID.
        The Stripe call is mocked.
        """
        mock_session = MagicMock()
        mock_session.id = "cs_test_123"
        mock_checkout_create.return_value = mock_session

        data = {"priceId": "price_base_123"}
        response = self.client.post(reverse('create-checkout-session'), data)

        self.assertEqual(response.status_code, 200)
        self.assertIn("id", response.json())
        self.assertEqual(response.json()['id'], "cs_test_123")

    @patch('stripe.checkout.Session.retrieve')
    @patch('stripe.Subscription.retrieve')
    def test_verify_checkout_session_paid(self, mock_subscription_retrieve, mock_session_retrieve):
        """
        Ensures that a successfully paid Stripe checkout session activates
        a subscription and stores subscription ID in the database.
        """
        session_id = "cs_test_123"

        # Mock checkout session
        mock_session = MagicMock()
        mock_session.id = session_id
        mock_session.payment_status = "paid"
        mock_session.subscription = "sub_test_123"
        mock_session.client_reference_id = self.user.id
        mock_session.metadata = {}
        mock_session_retrieve.return_value = mock_session

        # Mock subscription retrieval from Stripe
        now = timezone.now()
        mock_subscription_retrieve.return_value = {
            "id": "sub_test_123",
            "customer": "cus_test123",
            "plan": {"interval": "month"},
            "trial_end": None,
            "current_period_start": int(now.timestamp()),
            "current_period_end": int((now + timedelta(days=30)).timestamp()),
            "cancel_at_period_end": False,
            "status": "active"
        }

        response = self.client.get(reverse('verify-checkout-session', kwargs={'session_id': session_id}))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'success')
        self.assertTrue(
            Subscription.objects.filter(user=self.user, stripe_subscription_id="sub_test_123").exists()
        )

    def test_subscription_details_no_subscription(self):
        """
        Ensures API returns 404 when requesting subscription details without an existing subscription.
        """
        response = self.client.get(reverse('subscription-details'))
        self.assertEqual(response.status_code, 404)

    def test_subscription_details_exists(self):
        """
        Ensures subscription details are returned correctly when subscription exists.
        """
        Subscription.objects.create(
            user=self.user,
            stripe_subscription_id="sub_test_999",
            start_date="2024-01-01T00:00:00Z",
            end_date="2024-12-31T00:00:00Z",
            status="active",
            active=True
        )
        response = self.client.get(reverse('subscription-details'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['stripe_subscription_id'], "sub_test_999")

    def test_subscription_trial_days_left(self):
        """
        Ensures correct calculation of remaining trial days.
        """
        trial_end = timezone.now() + timedelta(days=10)
        sub = Subscription.objects.create(
            user=self.user,
            status="trialing",
            start_date=timezone.now(),
            trial_end_date=trial_end,
            end_date=trial_end,
            active=True
        )
        self.assertTrue(sub.is_trial())
        self.assertGreaterEqual(sub.trial_days_left(), 9)

    def test_subscription_is_active_false_when_suspended(self):
        """
        Suspended subscriptions should not be treated as active.
        """
        sub = Subscription.objects.create(
            user=self.user,
            status="active",
            suspended_due_to_payment_failure=True,
            active=True
        )
        self.assertFalse(sub.is_active())

    def test_subscription_is_active_true_for_valid_active(self):
        """
        Valid non-suspended active subscriptions should be treated as active.
        """
        end = timezone.now() + timedelta(days=30)
        sub = Subscription.objects.create(
            user=self.user,
            status="active",
            end_date=end,
            active=True
        )
        self.assertTrue(sub.is_active())

    def test_subscription_extra_users_default_zero(self):
        """
        Extra users count should default to zero.
        """
        sub = Subscription.objects.create(
            user=self.user,
            status="active",
            end_date=timezone.now() + timedelta(days=30),
            active=True
        )
        self.assertEqual(sub.extra_users_count, 0)

    def test_subscription_pending_cancel_flag(self):
        """
        Validates that pending cancellation flag is stored correctly.
        """
        sub = Subscription.objects.create(
            user=self.user,
            status="active",
            pending_cancel=True,
            active=True
        )
        self.assertTrue(sub.pending_cancel)

    def test_subscription_str_representation(self):
        """
        Ensures __str__ includes user email and subscription status.
        """
        sub = Subscription.objects.create(
            user=self.user,
            status="active",
            stripe_subscription_id="sub_repr_test",
            active=True
        )
        self.assertIn(self.user.email, str(sub))

    def test_subscription_is_not_active_after_end_date(self):
        """
        Subscriptions with an end date in the past should be considered inactive.
        """
        sub = Subscription.objects.create(
            user=self.user,
            status="active",
            end_date=timezone.now() - timedelta(days=1),
            active=True
        )
        self.assertFalse(sub.is_active())

    def test_subscription_trial_days_zero_when_no_trial_end(self):
        """
        Trial days should return 0 if no trial end date is defined.
        """
        sub = Subscription.objects.create(
            user=self.user,
            status="trialing",
            active=True
        )
        self.assertEqual(sub.trial_days_left(), 0)
