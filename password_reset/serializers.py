from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password as django_validate_password


class PasswordResetSerializer(serializers.Serializer):
    """
    Serializer used for requesting a password reset email.
    """
    email = serializers.EmailField()


class SetNewPasswordSerializer(serializers.Serializer):
    """
    Serializer for setting a new password after a valid reset token.
    Includes field validation and Django's built-in password validator.
    """

    password = serializers.CharField(
        write_only=True,
        required=True,
        min_length=8,
        help_text="New password (minimum 8 characters)."
    )
    confirm_password = serializers.CharField(
        write_only=True,
        required=True,
        min_length=8,
        help_text="Password confirmation."
    )

    def validate_password(self, value):
        """
        Validate password length and check Django password validators.
        """
        if len(value) < 8:
            raise serializers.ValidationError("Password must be at least 8 characters long.")
        
        # Use Django's built-in security validations (uppercase, numeric, similarity etc.)
        django_validate_password(value)
        return value

    def validate(self, data):
        """
        Ensure password and confirm_password match.
        """
        if data["password"] != data["confirm_password"]:
            raise serializers.ValidationError({
                "confirm_password": "Passwords do not match."
            })

        # Run password validation
        self.validate_password(data["password"])
        return data
