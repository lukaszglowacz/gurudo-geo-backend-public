from django.urls import path
from .views import EmployeeContactView, CompanyContactView

urlpatterns = [
    # Contact form submission for employees
    path(
        "employee/",
        EmployeeContactView.as_view(),
        name="employee-contact",
    ),

    # Contact form submission for company representatives
    path(
        "company/",
        CompanyContactView.as_view(),
        name="company-contact",
    ),
]
