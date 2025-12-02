# orders/urls.py

from django.urls import path
from .views import (
    OrderStartView,
    OrderActiveListView,
    OrderEndView,
    OrderFinishedListView,
    OrderRetrieveUpdateDestroyView,
)

urlpatterns = [
    # Start a new order
    path("start/", OrderStartView.as_view(), name="order-start"),

    # List all active (ongoing) orders
    path("active/", OrderActiveListView.as_view(), name="order-active"),

    # Mark an active order as finished
    path("end/<int:pk>/", OrderEndView.as_view(), name="order-end"),

    # List all finished orders
    path("", OrderFinishedListView.as_view(), name="order-finished"),

    # Retrieve, update or delete a specific order
    path("<int:pk>/", OrderRetrieveUpdateDestroyView.as_view(), name="order-retrieve-update-destroy"),
]
