from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from src.core.bll import get_action_urls
from src.services.doctor.models import Doctor, DoctorServices
from src.services.organization.models import Department
from src.services.users.models import User


class Appointment(models.Model):
    allowed_actions = ["detail", "update"]

    APPOINTMENT_CHOICES = (
        ('accepted', _("Accepted")),
        ('pending', _("Pending")),
        ('cancelled', _("Cancelled"))
    )
    APPOINTMENT_TYPE_CHOICES = (
        ('online', _("Online")),
        ('video', _("Video Call")),
        ('audio', _("Audio Call")),
        ('clinic', _("Clinic")),
        ('physical', _("Physical"))
    )

    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.CASCADE,
        related_name='appointments',
        help_text=_("The doctor assigned to the appointment.")
    )
    patient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='appointments',
        help_text=_("The patient who has scheduled the appointment.")
    )
    appointment_type = models.CharField(choices=APPOINTMENT_TYPE_CHOICES, max_length=200, null=True, blank=True)
    appointment_date = models.DateTimeField(
        help_text=_("The scheduled date and time for the appointment.")
    )
    start_time = models.TimeField()
    end_time = models.TimeField()
    description = models.CharField(
        max_length=50,
        help_text=_("A brief description of the appointment's purpose.")
    )

    status = models.CharField(
        choices=APPOINTMENT_CHOICES,
        default="pending",
        max_length=20,
        help_text=_("Current status of the appointment (e.g., pending, accepted, cancelled).")
    )
    is_active = models.BooleanField(
        default=True,
        help_text=_("Indicates whether the appointment is active.")
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Appointment with Dr. {self.doctor} for {self.patient}"

    class Meta:
        verbose_name = _("Appointment")
        verbose_name_plural = _("Appointments")
        ordering = ['appointment_date']

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return ['doctor', 'patient', 'appointment_type', 'appointment_date', 'start_time', 'end_time', 'description',
                'status']

    def get_action_urls(self, user):
        return get_action_urls(self, user, False)

    def get_organization(self):
        return self.doctor.user.get_organization()


class AppointmentServices(models.Model):
    """
    Stores services associated with an appointment.
    """
    appointment = models.ForeignKey(
        Appointment,
        on_delete=models.CASCADE,
        related_name='services',
        help_text=_("The appointment to which these services are linked.")
    )
    service = models.ForeignKey(
        DoctorServices,
        on_delete=models.CASCADE,
        related_name='appointment_services',
        help_text=_("The service provided during the appointment.")
    )
    is_active = models.BooleanField(
        default=True,
        help_text=_("Indicates whether the service is currently active.")
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Service for {self.appointment}"

    class Meta:
        verbose_name = _("Appointment Service")
        verbose_name_plural = _("Appointment Services")
        ordering = ['created_at']


class AppointmentTransaction(models.Model):
    PAYMENT_METHODS = [
        ('cash', _('Cash')),
        ('card', _('Credit/Debit Card')),
        ('upi', _('UPI')),
        ('online', _('Online Payment')),
        ('insurance', _('Insurance')),
    ]

    STATUS_CHOICES = [
        ('pending', _('Pending')),
        ('completed', _('Completed')),
        ('failed', _('Failed')),
        ('refunded', _('Refunded')),
    ]

    appointment = models.ForeignKey(
        Appointment,
        on_delete=models.CASCADE,
        related_name='transactions',
        help_text=_("The appointment related to this payment transaction.")
    )
    transaction_id = models.CharField(
        max_length=100,
        unique=True,
        help_text=_("Unique identifier for the transaction.")
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text=_("The amount paid for the appointment.")
    )
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHODS,
        help_text=_("The payment method used (e.g., cash, card, UPI).")
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        help_text=_("The current status of the payment transaction.")
    )
    payment_date = models.DateTimeField(
        auto_now_add=True,
        help_text=_("The date and time when the payment was made.")
    )
    notes = models.TextField(
        blank=True,
        null=True,
        help_text=_("Additional notes related to the payment transaction.")
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Transaction {self.transaction_id} for {self.appointment.patient}"

    class Meta:
        verbose_name = _("Appointment Transaction")
        verbose_name_plural = _("Appointment Transactions")
        ordering = ['-payment_date']


class ConsentForm(models.Model):
    """
    Stores patient consent for telemedicine, data sharing, or other procedures.
    """
    CONSENT_TYPES = [
        ('telemedicine', _('Telemedicine Consultation')),
        ('data_sharing', _('Data Sharing with Third Parties')),
        ('recording', _('Session Recording')),
        ('treatment', _('Medical Treatment')),
    ]

    patient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='consent_forms',
        help_text=_("The patient providing consent.")
    )
    consent_type = models.CharField(
        max_length=50,
        choices=CONSENT_TYPES,
        help_text=_("The type of consent being provided.")
    )
    appointment = models.ForeignKey(
        Appointment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='consent_forms',
        help_text=_("The appointment associated with this consent, if applicable.")
    )
    details = models.TextField(
        help_text=_("Details of the consent, including terms and conditions.")
    )
    is_consented = models.BooleanField(
        default=False,
        help_text=_("Indicates whether the patient has provided consent.")
    )
    consent_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text=_("The date and time when consent was provided.")
    )
    expiry_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text=_("The date and time when the consent expires, if applicable.")
    )
    is_active = models.BooleanField(
        default=True,
        help_text=_("Indicates whether the consent form is active.")
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.patient} - {self.get_consent_type_display()} Consent"

    class Meta:
        verbose_name = _("Consent Form")
        verbose_name_plural = _("Consent Forms")
        ordering = ['-created_at']

    def clean(self):
        if self.is_consented and not self.consent_date:
            raise ValidationError(_('Consent date is required when consent is provided.'))
        if self.consent_date and not self.is_consented:
            raise ValidationError(_('Consent must be marked as provided if a consent date is set.'))
