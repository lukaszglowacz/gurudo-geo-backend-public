from django.db import models
from django.conf import settings
from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError
import random
from django.apps import apps
from PIL import Image
from io import BytesIO
from django.core.files.uploadedfile import InMemoryUploadedFile
import sys


organisation_number_regex = RegexValidator(
    regex=r"^\d{6}-\d{4}$",
    message="Invalid organisation number. Expected format: XXXXXX-XXXX",
)

address_regex = RegexValidator(
    regex=r"^[A-Za-zÀ-ÖØ-öø-ÿ0-9\s\-\.,]+ \d{1,5}, \d{3} \d{2} [A-Za-zÀ-ÖØ-öø-ÿ\s\-]+$",
    message=(
        "Invalid address format. Example: Martingalesgatan 37, 183 74 Täby"
    ),
)


class CompanyProfile(models.Model):
    """
    Represents a company (employer) profile linked to a user account.

    Stores core company data, a unique activation code, billing identity
    (organisation number) and a reference to the Stripe customer.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="company_profile",
    )
    company_name = models.CharField(max_length=255)
    organisation_number = models.CharField(
        max_length=11,
        unique=True,
        validators=[organisation_number_regex],
    )
    address = models.CharField(
        max_length=255,
        validators=[address_regex],
    )
    image = models.ImageField(
        upload_to="company_images/",
        default="company_images/default_company_profile.png",
    )
    company_code = models.CharField(
        max_length=6,
        unique=True,
        help_text="Activation code used by employees to join this company.",
    )
    stripe_customer_id = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="ID of the Stripe customer associated with this company.",
    )

    def save(self, *args, **kwargs):
        """
        On save:
        - Generate a unique company_code if missing.
        - Compress and resize the uploaded image (if not default).
        """
        if not self.company_code:
            tries = 0
            while True:
                tries += 1
                code = str(random.randint(0, 99999)).zfill(5)
                if not CompanyProfile.objects.filter(company_code=code).exists():
                    self.company_code = code
                    break
                if tries > 10:
                    raise ValidationError(
                        "Could not generate a unique activation code. Please try again."
                    )

        # Resize the image if it's not the default placeholder
        if (
            self.image
            and self.image.name != "company_images/default_company_profile.png"
        ):
            try:
                img = Image.open(self.image)

                # Convert to RGB if the image has transparency (e.g. PNG)
                if img.mode in ("RGBA", "P"):
                    img = img.convert("RGB")

                # Resize to a maximum of 500x500 pixels
                img.thumbnail((500, 500))

                # Save to an in-memory buffer
                output = BytesIO()
                img.save(output, format="JPEG", quality=85)
                output.seek(0)

                # Replace the image with the compressed version
                self.image = InMemoryUploadedFile(
                    output,
                    "ImageField",
                    f"{self.image.name.split('.')[0]}.jpg",
                    "image/jpeg",
                    sys.getsizeof(output),
                    None,
                )
            except Exception as e:
                # In production you might want to log this instead of printing
                print("Image compression failed:", e)

        super().save(*args, **kwargs)

    def clean(self):
        """
        Additional validation to enforce unique organisation number
        across all company profiles (excluding the current instance).
        """
        if (
            CompanyProfile.objects.exclude(id=self.id)
            .filter(organisation_number=self.organisation_number)
            .exists()
        ):
            raise ValidationError("This organisation number is already in use.")

    def delete(self, *args, **kwargs):
        """
        Deletes all employee users linked to this company before
        removing the company profile itself.
        """
        Profile = apps.get_model("profiles", "Profile")
        employees = Profile.objects.filter(company=self)

        for employee in employees:
            # Deleting the user will also remove the related profile.
            employee.user.delete()

        super().delete(*args, **kwargs)

    def __str__(self):
        return self.company_name
