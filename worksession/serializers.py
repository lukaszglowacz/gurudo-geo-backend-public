# worksession/serializers.py

from rest_framework import serializers
from .models import WorkSession, Profile, Workplace

class SimpleProfileSerializer(serializers.ModelSerializer):
    # Expose user's email from the related user model
    user_email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = Profile
        # Minimal profile fields used inside WorkSessionSerializer
        fields = ['id', 'full_name', 'personnummer', 'image', 'user_email']


class WorkSessionSerializer(serializers.ModelSerializer):
    # Use IDs for profile and workplace when creating/updating
    profile = serializers.PrimaryKeyRelatedField(queryset=Profile.objects.all())
    workplace = serializers.PrimaryKeyRelatedField(queryset=Workplace.objects.all(), allow_null=True)

    # Format timestamps in ISO-8601 for consistency
    start_time = serializers.DateTimeField(format='iso-8601')
    end_time = serializers.DateTimeField(format='iso-8601')

    # Computed field from the model (read-only)
    total_time = serializers.ReadOnlyField()

    # Historical workplace snapshot fields — always read-only
    workplace_street = serializers.CharField(read_only=True)
    workplace_street_number = serializers.CharField(read_only=True)
    workplace_postal_code = serializers.CharField(read_only=True)
    workplace_city = serializers.CharField(read_only=True)

    # Optional notes field available when ending a session
    notes = serializers.CharField(allow_blank=True, allow_null=True, required=False)

    class Meta:
        model = WorkSession
        fields = [
            'id', 'profile', 'workplace', 'start_time', 'end_time', 'total_time',
            'workplace_street', 'workplace_street_number',
            'workplace_postal_code', 'workplace_city', 'notes'
        ]

    def validate(self, data):
        """
        Ensure the end time is after the start time.
        This prevents invalid work sessions.
        """
        if 'end_time' in data and data.get('end_time') < data['start_time']:
            raise serializers.ValidationError("End time must be after start time")
        return data

    def to_representation(self, instance):
        """
        Override default representation:
        - Replace profile ID with full nested profile info (SimpleProfileSerializer)
        """
        representation = super().to_representation(instance)
        representation['profile'] = SimpleProfileSerializer(instance.profile).data
        return representation
