from django.contrib import admin
from .models import Employee


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    """
    Admin configuration for the Employee model.
    Provides basic list display and search functionality.
    """

    list_display = ("id", "user", "company", "created_at")
    search_fields = ("user__email", "company__company_name")
    list_filter = ("company",)
