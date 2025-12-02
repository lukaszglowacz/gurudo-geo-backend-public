from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import TokenRefreshView

from profiles.serializers import MyTokenObtainPairView
from .views import root_route


urlpatterns = [
    # Root health/info endpoint
    path("", root_route),

    # Django admin
    path("admin/", admin.site.urls),

    # System status & monitoring
    path("server/", include("serverstatus.urls")),

    # DRF built-in login/logout interface
    path("api-auth/", include("rest_framework.urls")),

    # User profiles
    path("profile/", include("profiles.urls")),

    # Workplace management
    path("workplace/", include("workplace.urls")),

    # Worksession tracking
    path("worksession/", include("worksession.urls")),

    # Live session module
    path("livesession/", include("livesession.urls")),

    # Employee endpoints
    path("employee/", include("employee.urls")),

    # JWT authentication
    path("api/token/", MyTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),

    # Password reset endpoints
    path("password-reset/", include("password_reset.urls")),

    # Accounts (registration, activation, deletion)
    path("accounts/", include("accounts.urls")),

    # Company profile CRUD
    path("company-profile/", include("company_profiles.urls")),

    # Contact forms
    path("contact/", include("contact.urls")),

    # Subscription + Stripe integration
    path("subscription/", include("subscription.urls")),

    # Orders, invoices, billing
    path("orders/", include("orders.urls")),
]
