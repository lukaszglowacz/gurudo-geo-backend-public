from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import IsAuthenticated

from .serializers import CompanyProfileSerializer
from .models import CompanyProfile


class CompanyProfileListCreateView(ListCreateAPIView):
    """
    Allows authenticated employers to list their company profile
    or create a new one.

    Employees do not have access to company profile data and will
    always receive an empty queryset.
    """

    serializer_class = CompanyProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_employer:
            return CompanyProfile.objects.filter(user=user)
        return CompanyProfile.objects.none()


class CompanyProfileDetailView(RetrieveUpdateDestroyAPIView):
    """
    Allows authenticated employers to retrieve, update, or delete
    their own company profile.

    Employees cannot access or modify company profiles and will
    always receive an empty queryset.
    """

    serializer_class = CompanyProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_employer:
            return CompanyProfile.objects.filter(user=user)
        return CompanyProfile.objects.none()
