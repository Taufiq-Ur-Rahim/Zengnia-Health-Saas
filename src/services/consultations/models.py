from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from django.db import models
from core import settings
from src.core.bll import get_action_urls
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType

from src.services.consultations.bll import validate_zoom_credentials, get_valid_zoom_token, create_zoom_meeting
from src.services.doctor.models import Doctor


class ZoomConfig(models.Model):
    view_prefix = "live_consultation"
    allowed_actions = ["update", "delete"]
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    zoom_client_id = models.CharField(max_length=255, null=True, blank=False)
    zoom_client_secret = models.CharField(max_length=255, null=True, blank=False)
    zoom_account_id = models.CharField(max_length=255, null=True, blank=False)

    access_token = models.TextField(null=True, blank=True)
    token_last_fetched = models.DateTimeField(null=True, blank=True)

    is_active = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True, help_text=_("Timestamp when the ZoomConfig created."))
    updated_at = models.DateTimeField(auto_now=True, help_text=_("Timestamp when the ZoomConfig was last updated."))

    def __str__(self):
        return self.zoom_client_id

    @property
    def get_display_fields(self):
        return ['zoom_client_id', 'zoom_client_secret', 'is_active', 'created_at']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)

    def clean(self):
        """
        Validates Zoom credentials and stores the access token if valid.
        """
        if self.zoom_client_id and self.zoom_client_secret and self.zoom_account_id:
            try:
                token = validate_zoom_credentials(
                    self.zoom_client_id,
                    self.zoom_client_secret,
                    self.zoom_account_id
                )
                self.access_token = token
                self.token_last_fetched = timezone.now()
                self.is_active = True
            except ValidationError as e:
                self.is_active = False
                self.access_token = None
                self.token_last_fetched = None
                raise e
        else:
            raise ValidationError("All Zoom credentials (Client ID, Secret, Account ID) must be provided.")


class BaseConsultation(models.Model):
    """Abstract base for all consultation types"""
    title = models.CharField(max_length=255, verbose_name="Consultation Title")
    consultation_date = models.DateTimeField(verbose_name="Consultation Date")

    PLATFORM_CHOICES = [
        ('zoom', 'Zoom'),
        ('jitsi', 'Jitsi'),
        ('google_meet', 'Google Meet'),
    ]
    platform_type = models.CharField(max_length=50, choices=PLATFORM_CHOICES, default="zoom")

    duration_minutes = models.PositiveIntegerField(verbose_name="Consultation Duration Minutes")

    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'patient'},
    )

    host_video = models.BooleanField(default=True)
    client_video = models.BooleanField(default=True)

    description = models.TextField(blank=True)

    meeting_id = models.CharField(max_length=500, blank=True, null=True)
    join_url = models.URLField(max_length=1000, blank=True, null=True)
    start_url = models.URLField(max_length=1000, blank=True, null=True)

    payment_amount = models.DecimalField(max_digits=10, decimal_places=2)

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('scheduled', 'Scheduled'),
        ('live', 'Live'),
        ('ended', 'Ended'),
        ('cancelled', 'Cancelled'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')

    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    allowed_actions = ["modal_detail", "update"]

    class Meta:
        abstract = True  # DRY principle — no table for this model


class PharmacistConsultation(BaseConsultation):
    """General consultation not tied to prescription order"""
    pharmacist = models.ForeignKey(
        'telepharmacy.Pharmacist', on_delete=models.CASCADE, related_name='pharmacist_consultations', null=True,
        blank=False,
    )

    CONSULTATION_TYPES = (
        ('new_medication', 'New Medication Counseling'),
        ('therapy_review', 'Medication Therapy Review'),
        ('side_effects', 'Side Effects Discussion'),
        ('general', 'General Consultation'),
    )
    order = models.ForeignKey(
        "telepharmacy.PrescriptionOrder", on_delete=models.CASCADE, related_name="consultations"
    )

    consultation_type = models.CharField(max_length=50, choices=CONSULTATION_TYPES)

    def __str__(self):
        return f"Consultation {self.consultation_type} - {self.patient}"

    @property
    def get_display_fields(self):
        return ['title', 'consultation_date', 'pharmacist', 'patient', 'consultation_type',
                'duration_minutes', 'status', 'created_at']

    @property
    def get_detail_fields(self):
        return ['meeting_id', 'title', 'pharmacist', 'patient', 'consultation_date', 'platform_type', 'order',
                'consultation_type',
                'duration_minutes', 'host_video', 'client_video', 'status', 'description', 'created_at']

    def get_action_urls(self, user):
        return get_action_urls(self, user, False)


class PharmacistConsultationNote(models.Model):
    """Notes specifically for PharmacistConsultation"""
    consultation = models.ForeignKey(
        "PharmacistConsultation",
        on_delete=models.CASCADE,
        related_name="pharmacist_notes"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    note = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Note for Pharmacist Consultation ({self.created_at})"

    @property
    def get_display_fields(self):
        return ['consultation', 'created_by', 'note', 'created_at']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class AppointmentConsultation(BaseConsultation):
    """Consultation tied directly to a prescription order"""
    doctor = models.ForeignKey(
        Doctor, on_delete=models.CASCADE, related_name="appointment_consultations"
    )

    CONSULTATION_TYPES = (
        ('appointment', 'Appointment'),
    )
    consultation_type = models.CharField(max_length=50, choices=CONSULTATION_TYPES, default="appointment")

    def __str__(self):
        return f"Appointment Consultation with - Dr. {self.doctor}"

    def get_action_urls(self, user):
        return get_action_urls(self, user, False)

    @property
    def get_display_fields(self):
        return ['title', 'doctor', 'patient', 'consultation_type', 'consultation_date',
                'duration_minutes', 'status', 'created_at']

    @property
    def get_detail_fields(self):
        return ['meeting_id', 'title', 'consultation_date', 'platform_type', 'doctor', 'order', 'consultation_type',
                'duration_minutes', 'host_video', 'client_video', 'status', 'description', 'created_at']


class AppointmentConsultationNote(models.Model):
    """Notes specifically for AppointmentConsultation"""
    consultation = models.ForeignKey(
        "AppointmentConsultation",
        on_delete=models.CASCADE,
        related_name="appointment_notes"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    note = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Note for Appointment Consultation ({self.created_at})"

    @property
    def get_display_fields(self):
        return ['consultation', 'created_by', 'note', 'created_at']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)
