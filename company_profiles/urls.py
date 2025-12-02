from django.urls import path
from .views import CompanyProfileListCreateView, CompanyProfileDetailView

urlpatterns = [
    # List all company profiles or create a new one
    path(
        "",
        CompanyProfileListCreateView.as_view(),
        name="company-profile-list-create",
    ),

    # Retrieve, update, or delete a specific company profile by ID
    path(
        "<int:pk>/",
        CompanyProfileDetailView.as_view(),
        name="company-profile-detail",
    ),
]
