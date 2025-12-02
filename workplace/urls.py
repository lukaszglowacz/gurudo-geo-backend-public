from django.urls import path
from .views import WorkplaceListCreateView, WorkplaceDetailView

# URL routing for Workplace endpoints:
# - '' → list all workplaces or create a new one
# - '<int:pk>/' → retrieve, update, or delete a specific workplace by ID
urlpatterns = [
    path('', WorkplaceListCreateView.as_view(), name='workplace-list'),
    path('<int:pk>/', WorkplaceDetailView.as_view(), name='workplace-detail'),
]
