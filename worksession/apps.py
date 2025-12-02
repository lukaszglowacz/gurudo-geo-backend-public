from django.apps import AppConfig


class WorksessionConfig(AppConfig):
    # Specifies the type of primary key to use for auto-generated fields
    default_auto_field = 'django.db.models.BigAutoField'
    
    # Defines the name of the Django app
    name = 'worksession'
