from datetime import timedelta
import logging

from django.db import models
from django.db.models import Sum, F
from django.utils import timezone

from company_profiles.models import CompanyProfile
from workplace.models import Workplace
from worksession.models import WorkSession

logger = logging.getLogger(__name__)


class Order(models.Model):
    """
    Represents a work order assigned to a specific workplace and company.

    The order aggregates the total tracked time from related WorkSession
    records within a given date range and can optionally be compared
    against an estimated number of hours.
    """

    STATUS_CHOICES = [
        ("active", "Active"),
        ("finished", "Finished"),
    ]

    company = models.ForeignKey(
        CompanyProfile,
        on_delete=models.CASCADE,
        related_name="orders",
    )
    name = models.CharField(max_length=255)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default="active",
    )
    workplace = models.ForeignKey(
        Workplace,
        on_delete=models.CASCADE,
        related_name="orders",
    )
    # Aggregated total time spent on this order (all employees)
    total_time = models.DurationField(default=timedelta)
    # Optional estimate used to calculate completion percentage
    estimated_hours = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Expected number of hours for this order.",
    )

    def __str__(self):
        return f"{self.name} - {self.company}"

    def _work_sessions_qs(self):
        """
        Base queryset for all work sessions that belong to this order:
        same company, same workplace, and within the date range.
        """
        return WorkSession.objects.filter(
            profile__company=self.company,
            workplace=self.workplace,
            start_time__gte=self.start_date,
            end_time__lte=self.end_date if self.end_date else timezone.now(),
        )

    def calculate_total_time(self):
        """
        Calculates and updates the total_time field with the sum of all
        work session durations that fall within the order's timeframe.
        """
        # Ensure workplace is set before aggregating
        if not self.workplace_id:
            self.total_time = timedelta()
            return

        total_duration = self._work_sessions_qs().aggregate(
            total_duration=Sum(F("end_time") - F("start_time"))
        )["total_duration"]

        # Ensure total_duration is a timedelta (fallback to zero)
        self.total_time = total_duration if total_duration else timedelta()

    def calculate_order_time(self):
        """
        Returns the total duration of all work sessions related to this order
        as a timedelta object.
        """
        total_duration = self._work_sessions_qs().aggregate(
            total_duration=Sum(F("end_time") - F("start_time"))
        )["total_duration"]

        return total_duration if total_duration else timedelta()

    @property
    def formatted_total_time(self):
        """
        Human-readable representation of total_time, e.g. '12 h, 30 min'.
        """
        total_seconds = int(self.total_time.total_seconds())
        hours, remainder = divmod(total_seconds, 3600)
        minutes = (remainder % 3600) // 60
        return f"{hours} h, {minutes} min"

    @property
    def order_time(self):
        """
        Human-readable representation of dynamically calculated order time.
        """
        total_duration = self.calculate_order_time()
        total_seconds = int(total_duration.total_seconds())
        hours, remainder = divmod(total_seconds, 3600)
        minutes = (remainder % 3600) // 60
        return f"{hours} h, {minutes} min"

    @property
    def completion_percentage(self):
        """
        Returns how much of the estimated_hours has been completed, in percent.
        If no estimate is defined, returns 0.
        """
        if self.estimated_hours:
            total_order_duration = self.calculate_order_time()
            total_hours = total_order_duration.total_seconds() / 3600
            return (total_hours / self.estimated_hours) * 100
        return 0

    def save(self, *args, **kwargs):
        """
        Validates the date range and updates total_time before saving.
        """
        if self.end_date and self.end_date < self.start_date:
            raise ValueError("End date cannot be earlier than start date.")
        self.calculate_total_time()
        super().save(*args, **kwargs)

    def get_employee_work_time(self):
        """
        Returns a mapping of employee full name -> total time spent
        on this order in 'X h, Y min' format.
        """
        sessions = (
            self._work_sessions_qs()
            .values("profile__first_name", "profile__last_name")
            .annotate(
                total_duration=Sum(F("end_time") - F("start_time"))
            )
        )

        employee_work_time = {}
        for session in sessions:
            total_seconds = int(session["total_duration"].total_seconds())
            hours, remainder = divmod(total_seconds, 3600)
            minutes = (remainder % 3600) // 60
            full_name = (
                f"{session['profile__first_name']} "
                f"{session['profile__last_name']}"
            )
            employee_work_time[full_name] = f"{hours} h, {minutes} min"

        logger.debug(
            f"Employee work time for order {self.id}: {employee_work_time}"
        )

        return employee_work_time
