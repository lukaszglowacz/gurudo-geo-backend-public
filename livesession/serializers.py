# livesession/serializers.py

from rest_framework import serializers
from .models import LiveSession
from profiles.models import Profile
from workplace.models import Workplace
from profiles.serializers import ProfileSerializer
from workplace.serializers import WorkplaceSerializer


class LiveSessionSerializer(serializers.ModelSerializer):
    """
    Serializer for the LiveSession model.

    Exposes a live work session together with basic profile and workplace data.
    Uses primary keys for writes and nested objects for reads.
    """

    profile = serializers.PrimaryKeyRelatedField(queryset=Profile.objects.all())
    workplace = serializers.PrimaryKeyRelatedField(queryset=Workplace.objects.all())
    start_time = serializers.DateTimeField(format="iso-8601", required=False)
    # Optional notes attached to the current live session
    notes = serializers.CharField(
        allow_blank=True,
        allow_null=True,
        required=False,
    )

    class Meta:
        model = LiveSession
        fields = [
            "id",
            "profile",
            "workplace",
            "start_time",
            "status",
            "notes",
        ]

    def create(self, validated_data):
        """
        Creates a new LiveSession instance.
        """
        return LiveSession.objects.create(**validated_data)

    def to_representation(self, instance):
        """
        Returns a nested representation including full profile
        and workplace data instead of just their primary keys.
        """
        representation = super().to_representation(instance)
        representation["profile"] = ProfileSerializer(instance.profile).data
        representation["workplace"] = WorkplaceSerializer(instance.workplace).data
        return representation
