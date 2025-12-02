#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys
import pathlib

# Load local environment variables from env.py if the file exists.
# This enables developers to store secrets locally without affecting production.
env_path = pathlib.Path(__file__).resolve().parent / 'env.py'
if env_path.exists():
    # Executes the contents of env.py, adding its variables to the environment.
    exec(open(env_path).read())

def main():
    """Run administrative tasks."""
    # Set default Django settings module if not already defined.
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'drf_api.settings')
    try:
        # Import Django’s management command handler.
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        # Raise a clear error if Django cannot be imported,
        # usually due to missing installation or incorrect environment.
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc

    # Execute command-line operations such as runserver, migrate, shell, etc.
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    # Entry point when executing the file directly.
    main()
