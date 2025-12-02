from django.apps import AppConfig

class PasswordResetConfig(AppConfig):
    """
    App configuration for the password reset functionality.
    
    This module contains logic for handling password reset requests,
    token generation and validation, and email delivery.
    """
    
    default_auto_field = "django.db.models.BigAutoField"
    name = "password_reset"
