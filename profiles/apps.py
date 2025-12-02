from django.apps import AppConfig


class ProfilesConfig(AppConfig):
    """
    App configuration for the profiles module.

    This application manages employee profile data including personal
    information, company assignments, and related profile utilities.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "profiles"
