# worksession/models.py

from django.db import models
from profiles.models import Profile
from workplace.models import Workplace
from django.core.exceptions import ValidationError


class WorkSession(models.Model):
    # Links the session to a specific employee profile
    profile = models.ForeignKey(
        Profile, on_delete=models.CASCADE, verbose_name="User profile"
    )

    # Links the session to a workplace; if deleted, keep session but set workplace to NULL
    workplace = models.ForeignKey(
        Workplace, on_delete=models.SET_NULL, null=True, verbose_name="Workplace"
    )

    # Start timestamp of the work session
    start_time = models.DateTimeField(verbose_name="Start time")

    # End timestamp of the work session
    end_time = models.DateTimeField(verbose_name="End time")

    # Snapshot of workplace data stored historically for archived sessions
    workplace_street = models.CharField(max_length=255, blank=True, null=True)
    workplace_street_number = models.CharField(max_length=10, blank=True, null=True)
    workplace_postal_code = models.CharField(max_length=7, blank=True, null=True)
    workplace_city = models.CharField(max_length=255, blank=True, null=True)

    # Optional notes added when closing a session
    notes = models.TextField(blank=True, null=True)  # Ensure notes field is present

    @property
    def total_time(self):
        """
        Returns the total worked time in a human-friendly format (hours and minutes).
        """
        if self.start_time and self.end_time:
            delta = self.end_time - self.start_time
            total_seconds = int(delta.total_seconds())
            hours, remainder = divmod(total_seconds, 3600)
            minutes = (remainder % 3600) // 60
            return f"{hours} h, {minutes} min"

    def __str__(self):
        """
        Human-readable representation of a work session, showing email + workplace snapshot.
        """
        return f"{self.profile.user.email} - {self.workplace_street} {self.workplace_street_number}, {self.workplace_postal_code} {self.workplace_city}"

    def clean(self):
        """
        Validation to ensure that end time is always later than start time.
        """
        if self.end_time < self.start_time:
            raise ValidationError("End time must be after start time")

    def save(self, *args, **kwargs):
        """
        Before saving:
        - Copy current workplace details into snapshot fields
        - This preserves workplace data even if the workplace is later edited or deleted
        """
        if self.workplace:
            self.workplace_street = self.workplace.street
            self.workplace_street_number = self.workplace.street_number
            self.workplace_postal_code = (
                self.workplace.postal_code[:7] if self.workplace.postal_code else None
            )
            self.workplace_city = self.workplace.city

        super(WorkSession, self).save(*args, **kwargs)
