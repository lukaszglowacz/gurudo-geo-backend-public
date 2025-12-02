from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from accounts.models import CustomUser
from company_profiles.models import CompanyProfile
from profiles.models import Profile
from unittest.mock import patch
from rest_framework_simplejwt.tokens import RefreshToken
import stripe


class AccountTests(APITestCase):
    """
    API test suite for the *accounts* module.

    Covers key happy-path and edge-case scenarios:
    - employee registration
    - company registration
    - account activation
    - account deletion
    - validation and duplicate handling.
    """

    # ------------------------------------------------------------------
    # 🟢 1. Employee registration – success
    # ------------------------------------------------------------------
    def test_employee_registration_success(self):
        employer = CustomUser.objects.create_user(
            email="company@example.com",
            password="securepassword",
            is_employer=True,
        )
        CompanyProfile.objects.create(
            user=employer,
            company_name="Test Company",
            organisation_number="123456-7890",
            address="Example Street 37, 123 45 Example City",
            company_code="99999",
        )

        data = {
            "email": "employee@example.com",
            "password": "Testpassword123",
            "first_name": "Anna",
            "last_name": "Karlsson",
            "personnummer": "900101-1234",
            "company_code": "99999",
        }
        response = self.client.post(reverse("employee-register"), data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            CustomUser.objects.filter(email="employee@example.com").exists()
        )
        self.assertTrue(Profile.objects.filter(personnummer="900101-1234").exists())

    # ------------------------------------------------------------------
    # 🔴 1a. Employee registration – invalid company_code
    # ------------------------------------------------------------------
    def test_employee_registration_invalid_company_code(self):
        data = {
            "email": "nouser@example.com",
            "password": "Testpassword123",
            "first_name": "Ola",
            "last_name": "Nowak",
            "personnummer": "900101-1234",
            "company_code": "BAD",  # does not exist
        }
        response = self.client.post(reverse("employee-register"), data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("company_code", response.data)

    # ------------------------------------------------------------------
    # 🔴 1b. Employee registration – duplicate email
    # ------------------------------------------------------------------
    def test_employee_registration_duplicate_email(self):
        CustomUser.objects.create_user(email="dup@example.com", password="x")
        response = self.client.post(
            reverse("employee-register"),
            {
                "email": "dup@example.com",
                "password": "Testpassword123",
                "first_name": "A",
                "last_name": "B",
                "personnummer": "900101-1234",
                "company_code": "11111",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    # ------------------------------------------------------------------
    # 🟢 2. Company registration – success (mock Stripe)
    # ------------------------------------------------------------------
    @patch("stripe.Customer.create")
    @patch("stripe.checkout.Session.create")
    def test_company_registration_success(
        self, mock_checkout_create, mock_customer_create
    ):
        mock_customer_create.return_value = stripe.Customer(id="cus_123456789")
        mock_checkout_create.return_value = stripe.checkout.Session(id="cs_test_123")

        data = {
            "email": "company@example.com",
            "password": "Testpassword123",
            "company_name": "Test Company AB",
            "organisation_number": "750101-4321",
            "address": "Example Street 37, 123 45 Example City",
        }
        response = self.client.post(reverse("company-register"), data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("checkout_session_id", response.data)
        self.assertTrue(
            CustomUser.objects.filter(email="company@example.com").exists()
        )

    # ------------------------------------------------------------------
    # 🔴 2a. Company registration – invalid organisation number
    # ------------------------------------------------------------------
    def test_company_registration_invalid_org_number(self):
        response = self.client.post(
            reverse("company-register"),
            {
                "email": "badorg@example.com",
                "password": "Testpassword123",
                "company_name": "BadOrg AB",
                "organisation_number": "INVALID",
                "address": "Street 1, 123 45 City",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("organisation_number", response.data)

    # ------------------------------------------------------------------
    # 🔴 2b. Company registration – duplicate email
    # ------------------------------------------------------------------
    @patch("stripe.Customer.create")
    @patch("stripe.checkout.Session.create")
    def test_company_registration_duplicate_email(self, m1, m2):
        m1.return_value = stripe.Customer(id="cus_X")
        m2.return_value = stripe.checkout.Session(id="cs_X")
        data = {
            "email": "dup2@example.com",
            "password": "Testpassword123",
            "company_name": "Example Company",
            "organisation_number": "750101-4321",
            "address": "Street 1, 123 45 City",
        }
        # First call – should succeed.
        self.client.post(reverse("company-register"), data)
        # Second call – should return 400 due to duplicate email.
        response = self.client.post(reverse("company-register"), data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    # ------------------------------------------------------------------
    # 🟢 3. Account activation – valid token
    # ------------------------------------------------------------------
    def test_activation_success(self):
        user = CustomUser.objects.create_user(
            email="activate@example.com",
            password="x",
            is_active=False,
        )
        token = str(RefreshToken.for_user(user).access_token)
        response = self.client.get(
            reverse("activate-account", kwargs={"token": token})
        )
        user.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(user.is_active)

    # ------------------------------------------------------------------
    # 🔴 3a. Account activation – invalid token
    # ------------------------------------------------------------------
    def test_activation_fails_for_invalid_token(self):
        response = self.client.get(
            reverse("activate-account", kwargs={"token": "invalidtoken"})
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    # ------------------------------------------------------------------
    # 🟢 4. User deletion – success
    # ------------------------------------------------------------------
    def test_user_deletion(self):
        user = CustomUser.objects.create_user(
            email="delete@example.com",
            password="Password123",
            is_active=True,
        )
        self.client.force_authenticate(user=user)
        response = self.client.delete(reverse("user-delete"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(
            CustomUser.objects.filter(email="delete@example.com").exists()
        )
