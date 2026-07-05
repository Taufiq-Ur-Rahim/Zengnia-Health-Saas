from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from src.core.bll import get_action_urls


class Doctor(models.Model):
    allowed_actions = ["detail", "update"]

    user = models.OneToOneField('users.User', on_delete=models.CASCADE, related_name='doctor_profile',
                                help_text=_("The user profile associated with the doctor."))
    organization = models.ForeignKey('organization.Organization', on_delete=models.CASCADE, related_name='doctors',
                                     help_text=_("The organization the doctor belongs to."), null=True, blank=True)
    doctor_department = models.ForeignKey('organization.Department', on_delete=models.CASCADE, related_name='doctors',
                                          help_text=_("The department within the organization the doctor works in."))
    designation = models.CharField(max_length=255, blank=True, null=True,
                                   help_text=_("The doctor’s professional designation (e.g., Consultant, Specialist)."))
    qualification = models.CharField(max_length=255, blank=True, null=True,
                                     help_text=_("The doctor’s academic qualifications (e.g., MBBS, MD)."))
    blood_group = models.CharField(max_length=3, blank=True, null=True,
                                   help_text=_("The doctor’s blood group (optional)."))
    experience = models.PositiveIntegerField(blank=True, null=True,
                                             help_text=_("The number of years of medical practice experience."))
    specialist = models.CharField(max_length=255, blank=True, null=True,
                                  help_text=_(
                                      "The doctor’s specialization or field of expertise (e.g., Cardiologist, Neurologist)."))
    appointment_fee = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True,
                                          help_text=_("The fee charged by the doctor for consultations."))
    description = models.TextField(blank=True, null=True,
                                   help_text=_("A brief description of the doctor’s profile or services offered."))

    is_active = models.BooleanField(default=True,
                                    help_text=_("Indicates if the doctor’s profile is currently active."))
    created_at = models.DateTimeField(auto_now_add=True,
                                      help_text=_("Timestamp when the doctor’s profile was created."))
    updated_at = models.DateTimeField(auto_now=True,
                                      help_text=_("Timestamp when the doctor’s profile was last updated."))

    def __str__(self):
        return f"{self.user.first_name} {self.user.last_name}"

    class Meta:
        verbose_name = _("Doctor")
        verbose_name_plural = _("Doctors")
        ordering = ['user__first_name', 'user__last_name']

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return [
            'user', 'doctor_department', 'designation', 'qualification', 'blood_group', 'experience',
            'specialist', 'appointment_fee', 'is_active', 'created_at'
        ]

    def get_action_urls(self, user):
        return get_action_urls(self, user, False)


class DoctorAvailability(models.Model):
    DAY_OF_WEEK_CHOICES = [
        ('Monday', _('Monday')),
        ('Tuesday', _('Tuesday')),
        ('Wednesday', _('Wednesday')),
        ('Thursday', _('Thursday')),
        ('Friday', _('Friday')),
        ('Saturday', _('Saturday')),
        ('Sunday', _('Sunday')),
    ]
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='availability_set',
                               help_text=_("The doctor whose availability is being recorded."))
    per_patient_time = models.PositiveIntegerField(default=30,
                                                   help_text=_("The time allocated per patient in minutes."))
    day_of_week = models.CharField(
        max_length=9,
        choices=DAY_OF_WEEK_CHOICES,
        help_text=_("The specific day of the week the doctor is available.")
    )
    start_time = models.TimeField(help_text=_("The start time of the doctor's availability period."))
    end_time = models.TimeField(help_text=_("The end time of the doctor's availability period."))
    created_at = models.DateTimeField(auto_now_add=True,
                                      help_text=_("Timestamp when the availability record was created."))
    updated_at = models.DateTimeField(auto_now=True,
                                      help_text=_("Timestamp when the availability record was last updated."))

    def __str__(self):
        return f"{self.doctor} - {self.day_of_week} ({self.start_time} - {self.end_time})"

    class Meta:
        verbose_name = _("Doctor Availability")
        verbose_name_plural = _("Doctor Availabilities")
        ordering = ['doctor', 'day_of_week', 'start_time']


class DoctorHoliday(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='holidays',
                               help_text=_("The doctor who is on holiday."))
    date = models.DateField(help_text=_("The date of the doctor’s holiday."))
    reason = models.CharField(max_length=255, blank=True, null=True,
                              help_text=_("The reason for the doctor’s holiday (optional)."))
    created_at = models.DateTimeField(auto_now_add=True,
                                      help_text=_("Timestamp when the holiday record was created."))
    updated_at = models.DateTimeField(auto_now=True,
                                      help_text=_("Timestamp when the holiday record was last updated."))

    def __str__(self):
        return f"{self.doctor} - {self.date} ({self.reason})"

    class Meta:
        verbose_name = _("Doctor Holiday")
        verbose_name_plural = _("Doctor Holidays")
        ordering = ['doctor', 'date']


class DoctorBreak(models.Model):
    TYPE_CHOICE = (
        ('every_day', _("Every Day")),
        ('single_day', _("Single Day")),
    )

    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='breaks',
                               help_text=_("The doctor who is taking the break."))
    type = models.CharField(max_length=20, choices=TYPE_CHOICE, default='every_day',
                            help_text=_("The type of break: 'every_day' or 'single_day'."))
    date = models.DateField(blank=True, null=True,
                            help_text=_("The date for a single day break (only required for 'single_day' type)."))
    start_time = models.TimeField(help_text=_("The start time of the break."))
    end_time = models.TimeField(help_text=_("The end time of the break."))
    created_at = models.DateTimeField(auto_now_add=True,
                                      help_text=_("Timestamp when the break record was created."))
    updated_at = models.DateTimeField(auto_now=True,
                                      help_text=_("Timestamp when the break record was last updated."))

    def __str__(self):
        return f"{self.doctor} - {self.start_time} - {self.end_time}"

    class Meta:
        verbose_name = _("Doctor Break")
        verbose_name_plural = _("Doctor Breaks")
        ordering = ['doctor', 'start_time']

    def clean(self):
        if self.type == 'single_day' and not self.date:
            raise ValidationError(_('Date is required for single day break.'))


class DoctorExperience(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE,
                               help_text=_("The doctor whose experience is being recorded."),
                               related_name='experiences')
    thumbnail_image = models.ImageField(upload_to='doctors/experience/thumbnails/', blank=True, null=True,
                                        help_text=_("An optional thumbnail image for the experience record."))
    organization = models.CharField(max_length=255,
                                    help_text=_("The organization where the doctor worked."))
    designation = models.CharField(max_length=255,
                                   help_text=_("The designation held by the doctor in that organization."))
    start_date = models.DateField(help_text=_("The start date of the experience."))
    end_date = models.DateField(blank=True, null=True,
                                help_text=_("The end date of the experience (optional)."))
    description = models.TextField(blank=True, null=True,
                                   help_text=_("A brief description of the experience (optional)."))
    created_at = models.DateTimeField(auto_now_add=True,
                                      help_text=_("Timestamp when the experience record was created."))
    updated_at = models.DateTimeField(auto_now=True,
                                      help_text=_("Timestamp when the experience record was last updated."))

    def __str__(self):
        return f"{self.doctor} - {self.organization} ({self.start_date} - {self.end_date})"

    class Meta:
        verbose_name = _("Doctor Experience")
        verbose_name_plural = _("Doctor Experiences")
        ordering = ['doctor', 'start_date']


class DoctorSpeciality(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='doctor_specialities',
                               help_text=_("The doctor whose speciality is being recorded."))
    speciality = models.CharField(max_length=255,
                                  help_text=_("The speciality or area of expertise of the doctor."))

    is_available = models.BooleanField(default=True,
                                       help_text=_("Whether this service is currently available."))
    created_at = models.DateTimeField(auto_now_add=True,
                                      help_text=_("Timestamp when the speciality record was created."))
    updated_at = models.DateTimeField(auto_now=True,
                                      help_text=_("Timestamp when the speciality record was last updated."))

    def __str__(self):
        return f"{self.doctor} - {self.speciality}"

    class Meta:
        verbose_name = _("Doctor Speciality")
        verbose_name_plural = _("Doctor Specialities")
        ordering = ['doctor', 'speciality']


class DoctorServices(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE,
                               related_name='doctor_services',
                               help_text=_("The doctor offering this service."))
    speciality = models.ForeignKey('ehr.Specialty', on_delete=models.CASCADE, related_name='services',
                                   help_text=_("The speciality to which the service belongs."))
    service_name = models.CharField(max_length=255, help_text=_("The name of the service offered."))
    description = models.TextField(blank=True, null=True, help_text=_("A brief description of the service (optional)."))
    price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True,
                                help_text=_("The price of the service (optional)."))
    duration_minutes = models.PositiveIntegerField(default=30,
                                                   help_text=_("Estimated duration in minutes."))

    is_active = models.BooleanField(default=True,
                                    help_text=_("Whether this service is currently available."))
    created_at = models.DateTimeField(auto_now_add=True,
                                      help_text=_("Timestamp when the service record was created."))
    updated_at = models.DateTimeField(auto_now=True,
                                      help_text=_("Timestamp when the service record was last updated."))

    def __str__(self):
        return f"{self.speciality} - {self.service_name}"

    class Meta:
        verbose_name = _("Doctor Service")
        verbose_name_plural = _("Doctor Services")
        ordering = ['doctor', 'speciality', 'service_name']
        unique_together = ['doctor', 'service_name']


class DoctorAward(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE,
                               help_text=_("The doctor who received the award."), related_name='awards')
    title = models.CharField(max_length=255,
                             help_text=_("The title of the award received by the doctor."))
    description = models.TextField(blank=True, null=True,
                                   help_text=_("A brief description of the award (optional)."))
    date_received = models.DateField(help_text=_("The date when the award was received."))
    created_at = models.DateTimeField(auto_now_add=True,
                                      help_text=_("Timestamp when the award record was created."))
    updated_at = models.DateTimeField(auto_now=True,
                                      help_text=_("Timestamp when the award record was last updated."))

    def __str__(self):
        return f"{self.doctor} - {self.title} ({self.date_received})"

    class Meta:
        verbose_name = _("Doctor Award")
        verbose_name_plural = _("Doctor Awards")
        ordering = ['doctor', 'date_received']


class DoctorClinic(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE,
                               help_text=_("The doctor who owns the clinic."), related_name='clinics')
    clinic_name = models.CharField(max_length=255,
                                   help_text=_("The name of the clinic owned by the doctor."))
    country = models.ForeignKey('core.Country', on_delete=models.SET_NULL, related_name='doctor_clinics',
                                help_text=_("The country where the clinic is located."), null=True, blank=False)
    city = models.CharField(max_length=100, blank=True, null=True,
                            help_text=_("The city where the clinic is located (optional)."))
    address = models.TextField(help_text=_("The address of the clinic."))
    latitude = models.FloatField()
    longitude = models.FloatField()
    fee = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True,
                              help_text=_("The consultation fee charged per appointment at the clinic."))
    created_at = models.DateTimeField(auto_now_add=True,
                                      help_text=_("Timestamp when the clinic record was created."))
    updated_at = models.DateTimeField(auto_now=True,
                                      help_text=_("Timestamp when the clinic record was last updated."))

    def __str__(self):
        return f"{self.clinic_name} ({self.doctor})"

    class Meta:
        verbose_name = _("Doctor Clinic")
        verbose_name_plural = _("Doctor Clinics")
        ordering = ['doctor', 'clinic_name']


class ClinicTiming(models.Model):
    DAYS = [
        ('Monday', 'Monday'),
        ('Tuesday', 'Tuesday'),
        ('Wednesday', 'Wednesday'),
        ('Thursday', 'Thursday'),
        ('Friday', 'Friday'),
        ('Saturday', 'Saturday'),
        ('Sunday', 'Sunday'),
    ]

    clinic = models.ForeignKey(DoctorClinic, on_delete=models.CASCADE,
                               help_text=_("The clinic for which the timing is set."))
    day = models.CharField(max_length=10, choices=DAYS)
    start_time = models.TimeField()
    end_time = models.TimeField()

    def __str__(self):
        return f"{self.clinic.clinic_name} - {self.day}"
