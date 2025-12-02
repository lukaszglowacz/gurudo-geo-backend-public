from django.urls import path
from .views import WorkSessionListView, WorkSessionDetailView

urlpatterns = [
    # Route for listing all work sessions or creating a new one
    path('', WorkSessionListView.as_view(), name='worksession-list'),

    # Route for retrieving, updating, or deleting a specific work session by ID
    path('<int:pk>/', WorkSessionDetailView.as_view(), name='worksession-detail'),
]
