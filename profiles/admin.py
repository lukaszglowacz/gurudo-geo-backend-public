from django.contrib import admin
from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    """
    Admin configuration for the Profile model.
    Displays key employee details and improves search and filtering
    capabilities in the Django admin interface.
    """

    list_display = (
        "id",
        "first_name",
        "last_name",
        "user_email",
        "personnummer",
        "company",
    )
    list_filter = ("company",)
    search_fields = ("first_name", "last_name", "user__email", "personnummer")

    @staticmethod
    def user_email(obj):
        return obj.user.email if obj.user else "-"
    user_email.short_description = "Email"
