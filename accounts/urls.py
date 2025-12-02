from django.urls import path
from .views import (
    EmployeeRegistrationView,
    CompanyRegistrationView,
    UserDeleteView,
    ActivateAccountView,
    VerifyCompanyCodeView,
    EmployerDeleteEmployeeView,
    ResendActivationView,
    check_account_type,
)

urlpatterns = [
    # Employee registration endpoint
    path(
        "register/employee/",
        EmployeeRegistrationView.as_view(),
        name="employee-register",
    ),

    # Company (employer) registration endpoint
    path(
        "register/company/",
        CompanyRegistrationView.as_view(),
        name="company-register",
    ),

    # Delete currently authenticated user
    path(
        "user/delete/",
        UserDeleteView.as_view(),
        name="user-delete",
    ),

    # Account activation using JWT token
    path(
        "activate/<str:token>/",
        ActivateAccountView.as_view(),
        name="activate-account",
    ),

    # Verify company code provided by employees during registration
    path(
        "verify-code/",
        VerifyCompanyCodeView.as_view(),
        name="verify-code",
    ),

    # Employer deleting one of their employees
    path(
        "employee/<int:user_id>/delete/",
        EmployerDeleteEmployeeView.as_view(),
        name="employer-delete-employee",
    ),

    # Resend email activation link
    path(
        "resend-activation/",
        ResendActivationView.as_view(),
        name="resend-activation",
    ),

    # Utility endpoint for checking whether a user is an employer or employee
    path(
        "check-account-type/",
        check_account_type,
        name="check-account-type",
    ),
]
