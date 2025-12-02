from django.contrib import admin
from .models import LiveSession


@admin.register(LiveSession)
class LiveSessionAdmin(admin.ModelAdmin):
    """
    Admin configuration for LiveSession model.
    Provides a clear overview of active and historical employee live sessions.
    """

    list_display = ("id", "profile", "workplace", "start_time", "end_time", "status")
    list_filter = ("status", "start_time", "workplace")
    search_fields = ("profile__first_name", "profile__last_name", "workplace__street")
    ordering = ("-start_time",)
