from django.apps import AppConfig


class LiveSessionConfig(AppConfig):
    """
    Application configuration for the LiveSession module.
    Responsible for real-time tracking of employee work sessions.
    """
    
    default_auto_field = "django.db.models.BigAutoField"
    name = "livesession"
