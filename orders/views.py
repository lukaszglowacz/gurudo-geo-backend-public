from django.utils import timezone
from rest_framework import generics, status, serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Order
from .serializers import OrderSerializer
from drf_api.permissions import IsEmployer


class OrderActiveListView(generics.ListAPIView):
    """
    Returns all active (ongoing) orders for the authenticated employer.
    """

    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated, IsEmployer]

    def get_queryset(self):
        return Order.objects.filter(
            status="active",
            company=self.request.user.company_profile,
        )


class OrderFinishedListView(generics.ListAPIView):
    """
    Returns all finished orders for the authenticated employer.
    """

    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated, IsEmployer]

    def get_queryset(self):
        return Order.objects.filter(
            status="finished",
            company=self.request.user.company_profile,
        )


class OrderRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a single order.

    - Only orders belonging to the employer's company are visible.
    - When an order is updated with status 'finished' and no end_date,
      the end_date is automatically set to today (with validation).
    """

    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated, IsEmployer]

    def get_queryset(self):
        return Order.objects.filter(company=self.request.user.company_profile)

    def perform_update(self, serializer):
        instance = serializer.save()

        # Auto-set end_date when order is marked as finished (if not provided)
        if instance.status == "finished" and not instance.end_date:
            instance.end_date = timezone.now().date()
            if instance.end_date < instance.start_date:
                raise serializers.ValidationError(
                    "End date cannot be earlier than start date."
                )
            instance.save()

    def perform_destroy(self, instance):
        instance.delete()


class OrderStartView(generics.CreateAPIView):
    """
    Creates a new active order for the authenticated employer.
    """

    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated, IsEmployer]

    def perform_create(self, serializer):
        serializer.save(company=self.request.user.company_profile)


class OrderEndView(generics.UpdateAPIView):
    """
    Marks an active order as finished and sets its end_date to today.

    Only active orders belonging to the employer's company can be ended.
    """

    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated, IsEmployer]

    def get_queryset(self):
        return Order.objects.filter(
            status="active",
            company=self.request.user.company_profile,
        )

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        end_date = timezone.now().date()

        if end_date < instance.start_date:
            return Response(
                {"detail": "End date cannot be earlier than start date."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        instance.end_date = end_date
        instance.status = "finished"
        instance.save()

        serializer = self.get_serializer(instance)
        return Response(serializer.data)
