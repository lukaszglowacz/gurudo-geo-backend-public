from rest_framework import serializers
from .models import CompanyProfile


class CompanyProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for exposing and updating company profile data.
    Includes related user metadata such as email and employer flag.
    """

    user_email = serializers.EmailField(source="user.email", read_only=True)
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    is_employer = serializers.BooleanField(source="user.is_employer", read_only=True)
    image = serializers.ImageField(required=False)

    class Meta:
        model = CompanyProfile
        fields = [
            "id",
            "user_id",
            "user_email",
            "company_name",
            "organisation_number",
            "address",
            "image",
            "company_code",
            "is_employer",
        ]

    def validate_organisation_number(self, value):
        """
        Ensures the organisation number is unique across all company profiles.
        """
        # If unchanged, allow it
        if self.instance and self.instance.organisation_number == value:
            return value

        if CompanyProfile.objects.filter(organisation_number=value).exists():
            raise serializers.ValidationError(
                "This organisation number is already in use."
            )

        return value
