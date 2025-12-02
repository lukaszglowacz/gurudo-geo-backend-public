from django.contrib import admin
from .models import Order


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    """
    Admin configuration for the Order model.
    Provides list display, filtering and search functionality
    for easier management of work orders.
    """

    list_display = [
        "id",
        "company",
        "name",
        "start_date",
        "end_date",
        "status",
        "workplace",
    ]

    list_filter = [
        "status",
        "start_date",
        "end_date",
        "company",
        "workplace",
    ]

    search_fields = [
        "name",
        "company__company_name",
        "workplace__street",
        "workplace__city",
    ]
