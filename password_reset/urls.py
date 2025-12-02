from django.urls import path
from .views import PasswordResetView, PasswordResetConfirmView, ChangePasswordView

urlpatterns = [
    # Request a password reset email
    path("", PasswordResetView.as_view(), name="password_reset"),

    # Validate reset token and allow user to set a new password
    path(
        "confirm/<uidb64>/<token>/",
        PasswordResetConfirmView.as_view(),
        name="password_reset_confirm"
    ),

    # Change password for an authenticated user
    path("change/", ChangePasswordView.as_view(), name="password_change"),
]
