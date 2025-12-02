"""
WSGI configuration for the drf_api project.

Exposes the WSGI callable as a module-level variable named ``application``.

For more details, see:
https://docs.djangoproject.com/en/3.2/howto/deployment/wsgi/
"""

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "drf_api.settings")

application = get_wsgi_application()
