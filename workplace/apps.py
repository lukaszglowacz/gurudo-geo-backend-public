from django.apps import AppConfig


class WorkplaceConfig(AppConfig):
    """
    Django application configuration for the Workplace app.

    This class defines metadata for the app and ensures Django
    recognizes it as a standalone application within the project.
    """
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'workplace'
