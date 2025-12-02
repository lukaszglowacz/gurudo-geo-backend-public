from django.db import models
from django.core.validators import RegexValidator
from django.conf import settings
from django.core.exceptions import ValidationError

from PIL import Image
from io import BytesIO
from django.core.files.uploadedfile import InMemoryUploadedFile
import sys

from .validators import validate_image_file_size, validate_image_dimensions


# Swedish personal identity number format: YYMMDD-XXXX
personnummer_regex = RegexValidator(
    regex=r'^\d{6}-\d{4}$',
    message='Invalid format. Expected: YYMMDD-XXXX'
)


class Profile(models.Model):
    """
    Represents an employee or employer profile containing personal details,
    company assignment, and profile image. This model is linked 1:1 with the
    user model and extends user information beyond authentication fields.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    company = models.ForeignKey(
        'company_profiles.CompanyProfile',
        on_delete=models.CASCADE,
        related_name='company_employees',
        null=True,
        blank=True
    )
    first_name = models.CharField(max_length=30)
    last_name = models.CharField(max_length=30)
    personnummer = models.CharField(
        max_length=11,
        unique=True,
        validators=[personnummer_regex]
    )
    image = models.ImageField(
        upload_to='employee_images/',
        default='employee_images/default_profile.jpg',
        validators=[validate_image_file_size, validate_image_dimensions]
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    activation_code = models.CharField(max_length=6, blank=True, null=True)

    @property
    def full_name(self):
        """Return full name of the profile."""
        return f"{self.first_name} {self.last_name}"

    def save(self, *args, **kwargs):
        """
        Normalize names and compress the uploaded image (unless using default).
        Ensures consistent capitalization and optimizes storage usage.
        """
        self.first_name = self.first_name.capitalize()
        self.last_name = self.last_name.capitalize()

        # Compress uploaded image
        if self.image and self.image.name != 'employee_images/default_profile.jpg':
            try:
                img = Image.open(self.image)

                # Convert to RGB if image contains transparency (e.g., PNG)
                if img.mode in ("RGBA", "P"):
                    img = img.convert("RGB")

                # Scale down to max 500x500 while keeping aspect ratio
                img.thumbnail((500, 500))

                # Save compressed image into memory buffer
                output = BytesIO()
                img.save(output, format='JPEG', quality=85)
                output.seek(0)

                # Replace the original image with the compressed version
                self.image = InMemoryUploadedFile(
                    output,
                    'ImageField',
                    f"{self.image.name.split('.')[0]}.jpg",
                    'image/jpeg',
                    sys.getsizeof(output),
                    None
                )

            except Exception as e:
                print("Image compression failed:", e)

        super().save(*args, **kwargs)

    def clean(self):
        """
        Ensure personal identity number (personnummer) is unique.
        """
        if Profile.objects.exclude(id=self.id).filter(personnummer=self.personnummer).exists():
            raise ValidationError("Personal identity number already in use.")

    def __str__(self):
        return self.full_name
