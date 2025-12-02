from django_filters import rest_framework as filters
from .models import WorkSession
from profiles.models import Profile
from workplace.models import Workplace
from django_filters import DateFilter

class WorkSessionFilter(filters.FilterSet):
    # Allows filtering by a specific employee profile (using its ID)
    profile = filters.ModelChoiceFilter(
        queryset=Profile.objects.all(),
        label="Profile",
        to_field_name="id"
    )

    # Allows filtering by a specific workplace (using its ID)
    workplace = filters.ModelChoiceFilter(
        queryset=Workplace.objects.all(),
        label="Workplace",
        to_field_name="id"
    )

    # Filters sessions that started on or after a selected date
    start_min = DateFilter(
        field_name="start_time",
        lookup_expr='date__gte'
    )

    # Filters sessions that started on or before a selected date
    start_max = DateFilter(
        field_name="start_time",
        lookup_expr='date__lte'
    )

    class Meta:
        # The filter applies to the WorkSession model
        model = WorkSession
        
        # Available filter fields exposed via API
        fields = ['profile', 'workplace', 'start_min', 'start_max']
