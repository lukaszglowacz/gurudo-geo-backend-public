from django.contrib import admin
from .models import Workplace

# Register the Workplace model in the Django admin panel.
# This allows administrators to list, view, edit and delete workplaces from the admin interface.
@admin.register(Workplace)
class WorkplaceAdmin(admin.ModelAdmin):
    """
    Admin configuration for the Workplace model.

    Since no customizations were needed, the default behavior of ModelAdmin is used.
    You can add search fields, filters, or list_display here in the future if needed.
    """
    pass
