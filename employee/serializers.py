# employee/serializers.py

from rest_framework import serializers
from django.db.models import Sum, F, ExpressionWrapper, fields

from profiles.models import Profile
from livesession.models import LiveSession
from worksession.models import WorkSession
from workplace.serializers import WorkplaceSerializer


class ProfileWithEmployeeSerializer(serializers.ModelSerializer):
    """
    Serializer combining profile data with employee-related session
    and workplace information.
    """

    current_session_start_time = serializers.SerializerMethodField()
    current_session_status = serializers.SerializerMethodField()
    current_workplace = serializers.SerializerMethodField()
    current_session_id = serializers.SerializerMethodField()
    user_email = serializers.SerializerMethodField()
    work_session = serializers.SerializerMethodField()
    company_name = serializers.SerializerMethodField()
    company_code = serializers.SerializerMethodField()
    user_id = serializers.IntegerField(source="user.id", read_only=True)

    class Meta:
        model = Profile
        fields = [
            "id",
            "user_id",
            "full_name",
            "user_email",
            "personnummer",
            "company_name",
            "company_code",
            "image",
            "current_session_start_time",
            "current_session_status",
            "current_workplace",
            "current_session_id",
            "work_session",
        ]

    def _get_latest_live_session(self, profile: Profile):
        """
        Helper method to fetch the latest LiveSession for a profile.
        """
        return (
            LiveSession.objects.filter(profile=profile)
            .order_by("-start_time")
            .select_related("workplace")
            .first()
        )

    def get_current_session_start_time(self, profile):
        session = self._get_latest_live_session(profile)
        return session.start_time.isoformat() if session else None

    def get_current_session_status(self, profile):
        session = self._get_latest_live_session(profile)
        return session.status if session else "Not working"

    def get_current_workplace(self, profile):
        session = self._get_latest_live_session(profile)
        if session and session.workplace:
            return WorkplaceSerializer(session.workplace).data
        return None

    def get_current_session_id(self, profile):
        session = self._get_latest_live_session(profile)
        return session.id if session else None

    def get_user_email(self, obj):
        return obj.user.email if obj and obj.user else None

    def get_work_session(self, obj):
        """
        Returns a list of historic work sessions with calculated duration,
        basic workplace address information and notes.
        """
        sessions = (
            WorkSession.objects.filter(profile=obj)
            .annotate(
                duration=ExpressionWrapper(
                    F("end_time") - F("start_time"),
                    output_field=fields.DurationField(),
                )
            )
            .select_related("workplace")
        )

        results = []
        for session in sessions:
            duration = session.duration
            hours, remainder = divmod(duration.total_seconds(), 3600)
            minutes = (remainder % 3600) // 60
            formatted_duration = f"{int(hours)} h, {int(minutes)} min"

            results.append(
                {
                    "id": session.id,
                    "workplace": {
                        "street": session.workplace_street,
                        "street_number": session.workplace_street_number,
                        "postal_code": session.workplace_postal_code,
                        "city": session.workplace_city,
                    },
                    "start_time": session.start_time.isoformat(),
                    "end_time": session.end_time.isoformat(),
                    "total_time": formatted_duration,
                    "notes": session.notes,
                }
            )

        return results

    def get_company_name(self, obj):
        if obj.company:
            return obj.company.company_name
        return None

    def get_company_code(self, obj):
        if obj.company:
            return obj.company.company_code
        return None
