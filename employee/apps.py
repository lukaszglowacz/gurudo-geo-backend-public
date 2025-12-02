from django.apps import AppConfig


class EmployeeConfig(AppConfig):
    """
    Application configuration for the Employee module.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "employee"
