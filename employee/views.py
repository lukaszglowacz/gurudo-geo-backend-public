import logging
import os
import calendar
from io import BytesIO
from datetime import timedelta

import pytz
import requests
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.timezone import make_aware, datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Spacer,
    Paragraph,
    Image,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen.canvas import Canvas
from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.generics import RetrieveUpdateDestroyAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import NotFound

from profiles.models import Profile
from .serializers import ProfileWithEmployeeSerializer
from drf_api.permissions import IsEmployer

# Set locale (fallbacks to default if specified one is not available)
import locale

try:
    locale.setlocale(locale.LC_TIME, "en_US.UTF-8")
except locale.Error:
    locale.setlocale(locale.LC_TIME, "")  # use system default locale


# Paths to font and logo assets
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POPPINS_REGULAR_PATH = os.path.join(
    BASE_DIR, "employee", "assets", "fonts", "Poppins-Regular.ttf"
)
POPPINS_BOLD_PATH = os.path.join(
    BASE_DIR, "employee", "assets", "fonts", "Poppins-Bold.ttf"
)
LOGO_PATH = os.path.join(
    BASE_DIR, "employee", "assets", "images", "logo_gurudo.png"
)

# Register Poppins font family
pdfmetrics.registerFont(TTFont("Poppins", POPPINS_REGULAR_PATH))
pdfmetrics.registerFont(TTFont("Poppins-Bold", POPPINS_BOLD_PATH))

logger = logging.getLogger(__name__)


class EmployeeList(generics.ListCreateAPIView):
    """
    Lists all employees linked to the employer's company
    or allows creating a new employee profile entry.
    """

    serializer_class = ProfileWithEmployeeSerializer
    permission_classes = [IsAuthenticated, IsEmployer]

    def get_queryset(self):
        user = self.request.user
        if user.is_employer:
            try:
                company_code = user.company_profile.company_code
                return (
                    Profile.objects.filter(
                        company__company_code=company_code
                    ).order_by("first_name")
                )
            except AttributeError:
                logger.error("Employer user does not have an associated company profile.")
                return Profile.objects.none()
        return Profile.objects.none()


class EmployeeDetail(RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a single employee profile
    belonging to the employer's company.
    """

    serializer_class = ProfileWithEmployeeSerializer
    permission_classes = [IsAuthenticated, IsEmployer]

    def get_queryset(self):
        user = self.request.user
        if user.is_employer:
            company_code = user.company_profile.company_code
            return (
                Profile.objects.filter(
                    company__company_code=company_code
                ).order_by("first_name")
            )
        return Profile.objects.none()

    def get_object(self):
        queryset = self.get_queryset()
        obj = get_object_or_404(queryset, pk=self.kwargs.get("pk"))
        return obj


class EmployeeMonthlySummaryPDF(APIView):
    """
    Generates a monthly PDF summary of tracked work sessions
    for a given employee profile.
    """

    permission_classes = [IsAuthenticated, IsEmployer]

    def get_profile(self, profile_id):
        logger.debug(f"Attempting to get profile with id {profile_id}")
        try:
            profile = Profile.objects.get(id=profile_id)
            logger.debug(f"Found profile: {profile}")
            return profile
        except Profile.DoesNotExist:
            logger.error(f"Profile with id {profile_id} not found")
            raise NotFound("Profile not found")

    def split_sessions_by_day(self, sessions):
        """
        Splits work sessions that span multiple days into
        day-bound segments to allow per-day aggregation.
        """
        split_sessions = []
        tz = pytz.timezone("Europe/Stockholm")

        for session in sessions:
            start = session.start_time.astimezone(tz)
            end = session.end_time.astimezone(tz)

            current_start = start

            while current_start < end:
                session_end_of_day = current_start.replace(
                    hour=23, minute=59, second=59, microsecond=999
                )
                session_end = min(end, session_end_of_day)

                split_sessions.append(
                    {
                        "start_time": current_start,
                        "end_time": session_end,
                        "workplace": session.workplace,
                        "profile": session.profile,
                    }
                )

                current_start = session_end + timedelta(seconds=1)

        return split_sessions

    def calculate_total_time(self, sessions):
        """
        Calculates total work time (hours, minutes) for all sessions.
        """
        total_duration = sum(
            (session["end_time"] - session["start_time"]).total_seconds()
            for session in sessions
        )
        total_hours, remainder = divmod(total_duration, 3600)
        total_minutes = remainder // 60
        return total_hours, total_minutes

    def get(self, request, *args, **kwargs):
        profile_id = kwargs.get("id")
        logger.debug(
            f"Received request for monthly summary PDF for profile_id={profile_id}"
        )

        year = int(request.query_params.get("year", datetime.now().year))
        month = int(request.query_params.get("month", datetime.now().month))
        logger.debug(f"Generating PDF for year={year}, month={month}")

        profile = self.get_profile(profile_id)
        logger.debug(f"Found profile: {profile}")

        start_date = make_aware(datetime(year, month, 1))
        last_day = calendar.monthrange(year, month)[1]
        end_date = make_aware(
            datetime(year, month, last_day, 23, 59, 59)
        )

        logger.debug(f"Filtering sessions between {start_date} and {end_date}")

        sessions = profile.worksession_set.filter(
            start_time__gte=start_date,
            start_time__lte=end_date,
        )

        split_sessions = self.split_sessions_by_day(sessions)

        days_in_month = [
            datetime(year, month, day).strftime("%Y-%m-%d")
            for day in range(1, last_day + 1)
        ]

        sessions_by_day = {}
        for session in split_sessions:
            day = session["start_time"].strftime("%Y-%m-%d")
            sessions_by_day.setdefault(day, []).append(session)

        buffer = BytesIO()

        # Custom canvas to render footer and logo on the last page
        class FooterCanvas(Canvas):
            def __init__(self, *args, **kwargs):
                Canvas.__init__(self, *args, **kwargs)
                self.pages = []

            def showPage(self):
                self.pages.append(dict(self.__dict__))
                self._startPage()

            def save(self):
                page_count = len(self.pages)
                for page in self.pages:
                    self.__dict__.update(page)
                    if self._pageNumber == page_count:
                        self.draw_footer()
                    Canvas.showPage(self)
                Canvas.save(self)

            def draw_footer(self):
                footer_style = ParagraphStyle(
                    "Footer",
                    parent=styles["Normal"],
                    fontName="Poppins",
                    fontSize=8,
                    textColor=colors.grey,
                    alignment=1,  # center
                )
                generation_date = datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
                footer = [
                    Paragraph(
                        "Document generated by the GURUDO application",
                        footer_style,
                    ),
                    Paragraph(
                        f"Generated at: {generation_date}",
                        footer_style,
                    ),
                    Paragraph("Contact: support@gurudo.com", footer_style),
                    Paragraph(
                        "© 2025 GURUDO. All rights reserved.",
                        footer_style,
                    ),
                ]

                # Place footer text
                for i, text in enumerate(footer):
                    w, h = text.wrap(doc.width, doc.bottomMargin)
                    text.drawOn(
                        self,
                        doc.leftMargin,
                        h + (i * 10) + 40,
                    )

                # Add logo on the last page
                logo_url = (
                    "https://chrono-media.ams3.cdn.digitaloceanspaces.com"
                    "/img_assets/logo.png"
                )
                response = requests.get(logo_url)
                if response.status_code == 200:
                    logo_data = BytesIO(response.content)
                    logo = Image(logo_data, width=30, height=30)
                    logo_h_position = (doc.width - 30) / 2 + doc.leftMargin
                    logo_v_position = doc.bottomMargin - 20
                    logo.drawOn(self, logo_h_position, logo_v_position)
                else:
                    logger.warning(
                        f"Failed to fetch logo from {logo_url}"
                    )

        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=0.4 * inch,
            leftMargin=0.4 * inch,
            topMargin=0.5 * inch,
            bottomMargin=0.5 * inch,
        )

        elements = []
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "Title",
            parent=styles["Normal"],
            fontName="Poppins-Bold",
            fontSize=14,
            textColor=colors.black,
            spaceAfter=12,
            alignment=1,  # center
        )
        header_style = ParagraphStyle(
            "Header",
            parent=styles["Normal"],
            fontName="Poppins",
            fontSize=10,
            textColor=colors.black,
            spaceAfter=6,
            alignment=0,  # left
        )
        normal_style = ParagraphStyle(
            "Normal",
            parent=styles["Normal"],
            fontName="Poppins",
            fontSize=10,
            textColor=colors.black,
            spaceAfter=6,
            alignment=1,  # center
        )

        # Title
        elements.append(Paragraph("Time tracking", title_style))
        elements.append(Spacer(1, 12))

        # Header Information
        total_hours, total_minutes = self.calculate_total_time(
            split_sessions
        )
        month_name = datetime(year, month, 1).strftime("%B")

        header_text = [
            Paragraph(f"<b>Employee:</b> {profile.full_name}", header_style),
            Paragraph(
                f"<b>Personal identity number:</b> {profile.personnummer}",
                header_style,
            ),
            Paragraph(f"<b>Email:</b> {profile.user.email}", header_style),
            Paragraph(
                f"<b>Month:</b> {month_name} {year}",
                header_style,
            ),
            Paragraph(
                f"<b>Total hours worked:</b> {int(total_hours)} h, {int(total_minutes)} min",
                header_style,
            ),
        ]

        for text in header_text:
            elements.append(text)

        elements.append(Spacer(1, 12))

        # Table for sessions
        session_data = [
            ["Date", "Start time", "End time", "Workplace", "Total hours"]
        ]

        for day in days_in_month:
            if day in sessions_by_day:
                daily_total = sum(
                    (
                        session["end_time"] - session["start_time"]
                    ).total_seconds()
                    for session in sessions_by_day[day]
                )
                daily_hours, daily_remainder = divmod(daily_total, 3600)
                daily_minutes = daily_remainder // 60

                first_entry = True
                for session in sessions_by_day[day]:
                    start_time_str = session["start_time"].strftime("%H:%M")
                    end_time_str = session["end_time"].strftime("%H:%M")
                    workplace = session["workplace"]
                    workplace_str = (
                        f"{workplace.street} "
                        f"{workplace.street_number}, "
                        f"{workplace.postal_code} "
                        f"{workplace.city}"
                    )

                    if first_entry:
                        session_data.append(
                            [
                                Paragraph(day, normal_style),
                                Paragraph(start_time_str, normal_style),
                                Paragraph(end_time_str, normal_style),
                                Paragraph(workplace_str, normal_style),
                                Paragraph(
                                    f"{int(daily_hours)} h, {int(daily_minutes)} min",
                                    normal_style,
                                ),
                            ]
                        )
                        first_entry = False
                    else:
                        session_data.append(
                            [
                                "",
                                Paragraph(start_time_str, normal_style),
                                Paragraph(end_time_str, normal_style),
                                Paragraph(workplace_str, normal_style),
                                "",
                            ]
                        )
            else:
                session_data.append(
                    [
                        Paragraph(day, normal_style),
                        Paragraph("No work", normal_style),
                        "",
                        "",
                        "",
                    ]
                )

        session_table = Table(
            session_data,
            colWidths=[
                1.25 * inch,
                1.00 * inch,
                1.00 * inch,
                3.00 * inch,
                1.25 * inch,
            ],
        )
        session_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (4, 0), colors.grey),
                    ("TEXTCOLOR", (0, 0), (4, 0), colors.whitesmoke),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("FONTNAME", (0, 0), (-1, -1), "Poppins"),
                    ("FONTSIZE", (0, 0), (-1, -1), 10),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                    ("TOPPADDING", (0, 0), (-1, -1), 10),
                    ("BACKGROUND", (1, 1), (-1, -1), colors.white),
                    ("GRID", (0, 0), (-1, -1), 1, colors.black),
                ]
            )
        )

        elements.append(session_table)
        elements.append(Spacer(1, 12))

        doc.build(elements, canvasmaker=FooterCanvas)

        buffer.seek(0)
        file_name = (
            f"{month_name}_{year}_{profile.personnummer}_"
            f"{profile.full_name.replace(' ', '_')}.pdf"
        )
        response = HttpResponse(buffer, content_type="application/pdf")
        response["Content-Disposition"] = (
            f'attachment; filename="{file_name}"'
        )
        return response
