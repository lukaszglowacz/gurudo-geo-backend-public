from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view()
def root_route(request):
    """
    Root endpoint for the API.
    Provides a simple welcome message and confirms the API is operational.
    """
    return Response({
        "message": "Welcome to the API. Powered by Lucka Baron Technology"
    })
