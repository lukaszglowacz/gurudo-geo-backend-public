from django.urls import path
from .views import (
    EmployeeList,
    EmployeeDetail,
    EmployeeMonthlySummaryPDF,
)

urlpatterns = [
    # List all employees or create a new employee entry
    path(
        "",
        EmployeeList.as_view(),
        name="employee-list",
    ),

    # Retrieve, update, or delete a specific employee by profile ID
    path(
        "<int:pk>/",
        EmployeeDetail.as_view(),
        name="employee-detail",
    ),

    # Generate a monthly PDF summary for a specific employee
    path(
        "<int:id>/monthly-summary-pdf/",
        EmployeeMonthlySummaryPDF.as_view(),
        name="employee-monthly-summary-pdf",
    ),
]
