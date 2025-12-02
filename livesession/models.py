from django.db import models
from django.conf import settings
from profiles.models import Profile
from workplace.models import Workplace


class LiveSession(models.Model):
    """
    Represents an active real-time work session started by an employee.
    Stores information about the user, assigned workplace, timestamps,
    and optional session notes.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.CASCADE,
        verbose_name="User",
    )
    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        verbose_name="Employee profile",
    )
    workplace = models.ForeignKey(
        Workplace,
        on_delete=models.CASCADE,
        verbose_name="Workplace",
    )
    start_time = models.DateTimeField(auto_now_add=True)
    
    # Default was "Trwa" — changed to an English equivalent
    status = models.CharField(
        max_length=15,
        default="Active",
        help_text="Current state of the live session (e.g., Active, Paused, Ended)."
    )

    # Added earlier — kept but with English comment & help text
    notes = models.TextField(
        blank=True,
        null=True,
        help_text="Optional notes or comments added during the session."
    )

    def __str__(self):
        return f"{self.user.email} | {self.start_time.strftime('%Y-%m-%d %H:%M')} | {self.status}"
