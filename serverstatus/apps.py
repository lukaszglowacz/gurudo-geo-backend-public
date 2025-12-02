from django.apps import AppConfig


class ServerStatusConfig(AppConfig):
    """
    App configuration for the server status module.

    This application provides basic health-check endpoints and utilities
    that allow monitoring of the API’s operational status.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "serverstatus"
