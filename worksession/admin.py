from django.contrib import admin
from .models import WorkSession

# Register the WorkSession model in the Django admin panel
# This allows administrators to view, edit, and manage WorkSession records
admin.site.register(WorkSession)
