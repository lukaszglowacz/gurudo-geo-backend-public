from django.core.mail import send_mail
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .forms import EmployeeContactForm, CompanyContactForm


class EmployeeContactView(APIView):
    """
    Handles contact form submissions from employees.
    Validates incoming form data and forwards the message via email.
    """

    def post(self, request, *args, **kwargs):
        form = EmployeeContactForm(request.data)

        if form.is_valid():
            subject = form.cleaned_data["subject"]
            message = form.cleaned_data["message"]
            email = form.cleaned_data["email"]
            first_name = form.cleaned_data["first_name"]
            last_name = form.cleaned_data["last_name"]
            company_name = form.cleaned_data["company_name"]

            full_message = (
                f"From: {first_name} {last_name}\n"
                f"Company: {company_name}\n"
                f"Email: {email}\n\n"
                f"Message:\n{message}"
            )

            send_mail(
                subject,
                full_message,
                settings.DEFAULT_FROM_EMAIL,
                [settings.DEFAULT_FROM_EMAIL],
                fail_silently=False,
            )

            return Response(
                {"detail": "Your message has been sent successfully!"},
                status=status.HTTP_200_OK,
            )

        return Response(
            {"detail": "Invalid form submission."},
            status=status.HTTP_400_BAD_REQUEST,
        )


class CompanyContactView(APIView):
    """
    Handles contact form submissions from company representatives.
    Validates input and forwards the message via email.
    """

    def post(self, request, *args, **kwargs):
        form = CompanyContactForm(request.data)

        if form.is_valid():
            subject = form.cleaned_data["subject"]
            message = form.cleaned_data["message"]
            email = form.cleaned_data["email"]
            company_name = form.cleaned_data["company_name"]

            full_message = (
                f"From: {company_name}\n"
                f"Email: {email}\n\n"
                f"Message:\n{message}"
            )

            send_mail(
                subject,
                full_message,
                settings.DEFAULT_FROM_EMAIL,
                [settings.DEFAULT_FROM_EMAIL],
                fail_silently=False,
            )

            return Response(
                {"detail": "Your message has been sent successfully!"},
                status=status.HTTP_200_OK,
            )

        return Response(
            {"detail": "Invalid form submission."},
            status=status.HTTP_400_BAD_REQUEST,
        )
