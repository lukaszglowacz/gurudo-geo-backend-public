from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

class ServerStatusView(APIView):
    authentication_classes = []  # Optional: remove auth requirements
    permission_classes = []      # Optional: allow public access

    def get(self, request, *args, **kwargs):
        return Response(
            {"status": "Server is running"},
            status=status.HTTP_200_OK
        )
