from django.db import models
from company_profiles.models import CompanyProfile


class Workplace(models.Model):
    """
    Model reprezentujący miejsce pracy przypisane do firmy.

    Przechowuje podstawowe dane adresowe oraz współrzędne geograficzne.
    Każde Workplace należy do jednego CompanyProfile.
    """

    # Nazwa ulicy (opcjonalna)
    street = models.CharField(max_length=255, blank=True, null=True)

    # Numer budynku (opcjonalny)
    street_number = models.CharField(max_length=255, blank=True, null=True)

    # Kod pocztowy (opcjonalny)
    postal_code = models.CharField(max_length=255, blank=True, null=True)

    # Miasto (opcjonalne)
    city = models.CharField(max_length=255, blank=True, null=True)

    # Szerokość geograficzna (wymagana)
    latitude = models.FloatField()

    # Długość geograficzna (wymagana)
    longitude = models.FloatField()

    # Firma, do której należy miejsce pracy
    company = models.ForeignKey(
        CompanyProfile,
        on_delete=models.CASCADE,
        related_name="workplaces"
    )
