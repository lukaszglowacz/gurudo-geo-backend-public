from django.urls import path
from . import views
from .views import (
    ProfileWorkSessionsView,
    ActiveProfileCountView,
    EmployeeActivationView,
)

urlpatterns = [
    # List all profiles or create a new one
    path("", views.ProfileList.as_view(), name="profile-list"),

    # Retrieve, update or delete a single profile by ID
    path("<int:pk>/", views.ProfileDetail.as_view(), name="profile-detail"),

    # List work sessions related to the authenticated profile
    path("worksessions/", ProfileWorkSessionsView.as_view(), name="profile-work-sessions"),

    # Get the number of active profiles (e.g., employees currently working)
    path("active-count/", ActiveProfileCountView.as_view(), name="active-profile-count"),

    # Activate employee profile via activation code
    path("activate/", EmployeeActivationView.as_view(), name="profile-activate"),
]
