# company_profiles/admin.py

from django.contrib import admin
from .models import CompanyProfile


@admin.register(CompanyProfile)
class CompanyProfileAdmin(admin.ModelAdmin):
    """
    Admin configuration for the CompanyProfile model.
    Displays basic company fields and improves list navigation.
    """

    list_display = ("company_name", "organisation_number", "company_code", "user")
    search_fields = ("company_name", "organisation_number", "company_code", "user__email")
    list_filter = ("created_at",)
