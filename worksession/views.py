from rest_framework import generics
from .models import WorkSession
from .serializers import WorkSessionSerializer
from rest_framework.permissions import IsAuthenticated
from .filters import WorkSessionFilter
from django_filters.rest_framework import DjangoFilterBackend

class WorkSessionListView(generics.ListCreateAPIView):
    """
    API view to list all work sessions or create a new work session.
    Only authenticated users can access this view.
    Supports filtering to allow users to search for specific work sessions.
    """
    queryset = WorkSession.objects.all()
    serializer_class = WorkSessionSerializer
    permission_classes = [IsAuthenticated]
    
    # Enables filtering capabilities using DjangoFilterBackend
    filter_backends = (DjangoFilterBackend,)
    
    # Specifies the custom filter class used to filter WorkSession data
    filterset_class = WorkSessionFilter  
    
    def get_queryset(self):
        """
        Returns ordered work sessions, showing the latest sessions first.
        Uses the default queryset but applies ordering by start_time.
        """
        return super().get_queryset().order_by('-start_time')


class WorkSessionDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    API view to retrieve, update, or delete a single work session.
    Uses select_related to improve performance when accessing related profile/workplace data.
    """
    queryset = WorkSession.objects.all().select_related('profile', 'workplace')
    serializer_class = WorkSessionSerializer
    permission_classes = [IsAuthenticated]

    def perform_update(self, serializer):
        """
        Handles custom update behavior when profile_id or workplace_id
        is sent in the request. Updates those fields manually before saving.
        """
        # Get optional profile/workplace updates from request data
        profile_id = self.request.data.get('profile_id')
        workplace_id = self.request.data.get('workplace_id')
        
        # Update fields if provided in the request payload
        if profile_id:
            serializer.instance.profile_id = profile_id
        if workplace_id:
            serializer.instance.workplace_id = workplace_id
        
        # Save the updated instance
        serializer.save()
