from django.db import models
from profiles.models import Profile


class Employee(models.Model):
    """
    Represents an employee within a company.

    The Employee model extends the Profile model by providing an additional
    abstraction layer for employee-specific logic. Each employee is uniquely
    linked to a Profile instance.
    """

    profile = models.OneToOneField(
        Profile,
        on_delete=models.CASCADE,
        related_name="employee",
    )

    def __str__(self):
        return f"{self.profile.first_name} {self.profile.last_name}"
