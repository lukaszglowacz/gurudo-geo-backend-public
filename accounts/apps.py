from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Application configuration for the Accounts app."""

    name = 'accounts'

    def ready(self):
        """
        Ensures Django loads signal handlers when the application starts.

        Importing the signals module here guarantees that all signal
        registrations are executed during application initialization.
        """
        import accounts.signals  # Register signal handlers
