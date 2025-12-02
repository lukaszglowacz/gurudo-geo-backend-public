from rest_framework import serializers
from .models import Workplace


class WorkplaceSerializer(serializers.ModelSerializer):
    """
    Serializer responsible for workplace validation and serialization.
    
    - `company` is read-only because it is assigned automatically on the backend.
    - `latitude` and `longitude` must be provided by the frontend.
    """

    class Meta:
        model = Workplace
        fields = [
            "id",
            "street",
            "street_number",
            "postal_code",
            "city",
            "company",
            "latitude",
            "longitude",
        ]
        # The company is determined by the employer user, not submitted from the frontend
        read_only_fields = ["company"]

    def create(self, validated_data):
        """
        Creates a new Workplace instance.
        Latitude and longitude are expected to come from the frontend.
        """
        # Extract coordinates from validated data
        lat = validated_data.pop("latitude", None)
        lng = validated_data.pop("longitude", None)

        # If coordinates are missing → raise an error
        if lat is None or lng is None:
            raise ValueError("Latitude and Longitude must be provided.")

        # Create the Workplace object
        workplace = Workplace.objects.create(
            latitude=lat,
            longitude=lng,
            **validated_data
        )
        return workplace

    def update(self, instance, validated_data):
        """
        Updates an existing Workplace instance.
        If latitude and longitude are included, update them as well.
        """
        # Extract coordinates if provided
        lat = validated_data.pop("latitude", None)
        lng = validated_data.pop("longitude", None)

        # Update coordinates if new ones were sent
        if lat is not None and lng is not None:
            instance.latitude = lat
            instance.longitude = lng
            instance.save()

        # Continue with the default update for other fields
        return super().update(instance, validated_data)
