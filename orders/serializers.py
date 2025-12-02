from django.utils import timezone
from rest_framework import serializers

from .models import Order
from worksession.models import WorkSession
from workplace.models import Workplace
from worksession.serializers import WorkSessionSerializer


class WorkplaceSerializer(serializers.ModelSerializer):
    """
    Lightweight representation of a workplace used inside the Order serializer.
    """

    class Meta:
        model = Workplace
        fields = ["id", "street", "street_number", "postal_code", "city"]


class OrderSerializer(serializers.ModelSerializer):
    """
    Serializer for Order objects.

    Exposes:
    - basic order metadata (company, name, date range, status)
    - nested workplace data (read-only) + workplace_id for writes
    - aggregated work sessions and formatted time information
    - per-employee work time and completion percentage.
    """

    work_sessions = serializers.SerializerMethodField()
    formatted_total_time = serializers.ReadOnlyField()
    employee_work_time = serializers.SerializerMethodField()
    order_time = serializers.ReadOnlyField()

    workplace = WorkplaceSerializer(read_only=True)
    workplace_id = serializers.PrimaryKeyRelatedField(
        queryset=Workplace.objects.all(),
        write_only=True,
    )

    class Meta:
        model = Order
        fields = [
            "id",
            "company",
            "name",
            "start_date",
            "end_date",
            "status",
            "workplace",
            "workplace_id",
            "work_sessions",
            "formatted_total_time",
            "employee_work_time",
            "completion_percentage",
            "estimated_hours",
            "order_time",
        ]
        read_only_fields = [
            "status",
            "formatted_total_time",
            "employee_work_time",
            "completion_percentage",
            "order_time",
        ]

    def get_work_sessions(self, obj):
        """
        Returns all WorkSession entries that belong to this order:
        same company, same workplace and within the date range.
        """
        sessions = WorkSession.objects.filter(
            profile__company=obj.company,
            workplace=obj.workplace,
            start_time__gte=obj.start_date,
            end_time__lte=obj.end_date if obj.end_date else timezone.now(),
        )
        return WorkSessionSerializer(sessions, many=True).data

    def get_employee_work_time(self, obj):
        """
        Delegates to the model helper to compute per-employee totals.
        """
        return obj.get_employee_work_time()

    def validate(self, data):
        """
        Ensure that end_date is not earlier than start_date.
        Works for both create and update.
        """
        start_date = self.instance.start_date if self.instance else data.get(
            "start_date"
        )
        end_date = data.get("end_date")

        if end_date and start_date and end_date < start_date:
            raise serializers.ValidationError(
                "End date cannot be earlier than start date."
            )
        return data

    def create(self, validated_data):
        """
        Creates a new Order instance.

        - workplace is passed through workplace_id (write-only field)
        - estimated_hours defaults to 100 if not provided.
        """
        workplace = validated_data.pop("workplace_id")

        if validated_data.get("estimated_hours") is None:
            validated_data["estimated_hours"] = 100

        order = Order.objects.create(workplace=workplace, **validated_data)
        return order

    def update(self, instance, validated_data):
        """
        Updates basic order fields.

        - name and end_date can be updated
        - when end_date is set and valid, the status is switched to 'finished'.
        """
        instance.name = validated_data.get("name", instance.name)
        instance.end_date = validated_data.get("end_date", instance.end_date)

        if instance.end_date:
            if instance.end_date < instance.start_date:
                raise serializers.ValidationError(
                    "End date cannot be earlier than start date."
                )
            instance.status = "finished"

        # Allow updating estimated hours as well
        if "estimated_hours" in validated_data:
            instance.estimated_hours = validated_data["estimated_hours"]

        instance.save()
        return instance
