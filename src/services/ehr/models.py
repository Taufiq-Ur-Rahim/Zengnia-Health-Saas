from django.db import models
from django.utils.translation import gettext_lazy as _
from src.core.bll import get_action_urls
from src.services.digital_signature.models import SignatureAuditLog
from src.services.organization.models import Organization
from src.services.users.models import User
from django.conf import settings


class MedicalCode(models.Model):
    """
    Comprehensive medical coding system for billing, telemedicine, and pharmacy
    """
    allowed_actions = ["update", "delete"]

    CODE_SYSTEMS = (
        ('icd10', 'ICD-10-CM (Diagnosis)'),
        ('icd10pcs', 'ICD-10-PCS (Procedures)'),
        ('cpt', 'CPT (Procedures)'),
        ('hcpcs', 'HCPCS (Supplies/Equipment)'),
        ('loinc', 'LOINC (Lab Tests)'),
        ('rxnorm', 'RxNorm (Medications)'),
        ('ndc', 'NDC (Drug Codes)'),
        ('snomed', 'SNOMED CT'),
    )

    CATEGORIES = (
        ('diagnosis', 'Diagnosis'),
        ('procedure', 'Procedure'),
        ('lab', 'Laboratory'),
        ('pharmacy', 'Pharmacy'),
        ('equipment', 'Medical Equipment'),
    )
    code = models.CharField(max_length=20, unique=True)
    description = models.TextField()
    code_type = models.CharField(max_length=10, choices=CODE_SYSTEMS)
    category = models.CharField(max_length=15, choices=CATEGORIES)
    effective_date = models.DateField()
    termination_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=['code', 'code_type'])]
        verbose_name = "Medical Code"
        verbose_name_plural = "Medical Codes"

    def __str__(self):
        return f"{self.code}"

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return ['code', 'description', 'code_type', 'effective_date']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class Encounter(models.Model):
    allowed_actions = ["update", "detail", "delete"]

    patient = models.ForeignKey('users.User', on_delete=models.CASCADE)
    appointment = models.ForeignKey('appointment.Appointment', on_delete=models.CASCADE, null=True, blank=True)
    doctor = models.ForeignKey('doctor.Doctor', on_delete=models.SET_NULL, null=True)
    encounter_type = models.CharField(max_length=20, choices=[
        ('virtual', 'Virtual'),
        ('in_person', 'In Person'),
        ('home_visit', 'Home Visit'),
    ])
    reason_for_visit = models.TextField()
    encounter_date = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.patient}-{self.encounter_type}"

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return ['patient', 'doctor', 'encounter_type', 'reason_for_visit', 'encounter_date', 'notes']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)

    class Meta:
        verbose_name = _("Encounter")
        verbose_name_plural = _("Encounters")
        ordering = ['-encounter_date']


class VitalSign(models.Model):
    allowed_actions = ["update", "delete"]
    encounter = models.ForeignKey(Encounter, on_delete=models.CASCADE, related_name='vital_signs')
    temperature_c = models.FloatField(null=True, blank=True)
    heart_rate = models.IntegerField(null=True, blank=True)
    blood_pressure_systolic = models.IntegerField(null=True, blank=True)
    blood_pressure_diastolic = models.IntegerField(null=True, blank=True)
    respiratory_rate = models.IntegerField(null=True, blank=True)
    oxygen_saturation = models.FloatField(null=True, blank=True)
    weight_kg = models.FloatField(null=True, blank=True)
    height_cm = models.FloatField(null=True, blank=True)
    recorded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Vitals - {self.encounter.patient.email} at {self.recorded_at}"

    class Meta:
        verbose_name = _("Vital Sign")
        verbose_name_plural = _("Vital Signs")
        ordering = ['-recorded_at']

    @property
    def get_display_fields(self):
        return ['encounter', 'temperature_c', 'heart_rate', 'blood_pressure_systolic',
                'blood_pressure_diastolic', 'respiratory_rate', 'oxygen_saturation', 'weight_kg', 'height_cm']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class Prescription(models.Model):
    allowed_actions = ["update", "delete"]
    patient = models.ForeignKey("users.User", on_delete=models.CASCADE, related_name='prescriptions',
                                help_text=_("The patient to whom the prescription is issued."))
    doctor = models.ForeignKey("doctor.Doctor", on_delete=models.CASCADE, related_name='prescriptions',
                               help_text=_("The doctor who issued the prescription."))
    encounter = models.ForeignKey(Encounter, on_delete=models.CASCADE, related_name='prescriptions',
                                  help_text=_("The Encounter associated with the prescription."))

    # FIXED: Changed from CharField to ForeignKey for MedicalCode
    medicine = models.ForeignKey(
        MedicalCode,
        on_delete=models.PROTECT,
        limit_choices_to={'code_type__in': ['rxnorm', 'ndc']},
        help_text=_("Standardized medication code from RxNorm or NDC.")
    )
    dosage = models.CharField(max_length=255, help_text=_("Dosage for the medicine"))
    frequency = models.CharField(max_length=100, help_text=_("How many times a day"))
    duration = models.PositiveIntegerField(help_text=_("Number of days to take the medicine"))
    quantity = models.PositiveIntegerField(help_text=_("Number of Quantity to of the medicine"), default=1)
    notes = models.TextField(blank=True, null=True, help_text=_("Additional notes related to the medicine"))

    status = models.CharField(max_length=20, choices=[('active', 'Active'), ('completed', 'Completed')],
                              default='active', help_text=_("Current status of the prescription."))
    note = models.TextField(help_text=_("Any additional notes from the doctor regarding the prescription."))

    # # Digital Signature Fields
    # digital_signature = models.TextField(blank=True, null=True, editable=False)
    # signature_timestamp = models.DateTimeField(null=True, blank=True, editable=False)
    # signature_hash = models.CharField(max_length=64, blank=True, null=True, editable=False)
    # is_signed = models.BooleanField(default=False)
    #
    # # Prescription validity
    # is_valid = models.BooleanField(default=False)
    # validation_errors = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True, help_text=_("Timestamp when the prescription was created."))
    updated_at = models.DateTimeField(auto_now=True, help_text=_("Timestamp when the prescription was last updated."))

    def __str__(self):
        return f"Prescription {self.id} - {self.patient} by Dr. {self.doctor}"

    class Meta:
        verbose_name = _("Prescription")
        verbose_name_plural = _("Prescriptions")

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return ['patient', 'doctor', 'encounter', 'status', 'note',
                'created_at', 'updated_at']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)

    # def generate_signature_data(self):
    #     """Generate the data string that will be signed"""
    #     signature_data = {
    #         'prescription_id': self.id,
    #         'patient_id': self.patient.id,
    #         'patient_name': self.patient.get_full_name(),
    #         'prescriber_id': self.doctor.id,
    #         'prescriber_name': self.doctor.user.get_full_name(),
    #         'medication_code': self.medicine.code,
    #         'medication_name': self.medicine.description,
    #         'dosage': self.dosage,
    #         'frequency': self.frequency,
    #         'duration': self.duration,
    #         'encounter_id': self.encounter.id,
    #         'created_at': self.created_at.isoformat(),
    #     }
    #     return json.dumps(signature_data, sort_keys=True)
    #
    # def sign_prescription(self, request=None):
    #     """Digitally sign the prescription"""
    #     if self.is_signed:
    #         raise ValidationError("Prescription is already signed")
    #
    #     if not hasattr(self.doctor, 'signature_profile') or not self.doctor.signature_profile.is_active:
    #         raise ValidationError("Prescriber does not have active digital signature")
    #
    #     signature_data = self.generate_signature_data()
    #     signature = self.doctor.signature_profile.sign_data(signature_data)
    #
    #     # Calculate hash for quick verification
    #     import hashlib
    #     hash_obj = hashlib.sha256(signature_data.encode())
    #
    #     self.digital_signature = signature
    #     self.signature_hash = hash_obj.hexdigest()
    #     self.signature_timestamp = timezone.now()
    #     self.is_signed = True
    #     self.is_valid = True
    #
    #     # Create audit log
    #     if request:
    #         SignatureAuditLog.objects.create(
    #             signature_profile=self.doctor.signature_profile,
    #             action='sign',
    #             document_type='prescription',
    #             document_id=self.id,
    #             ip_address=self.get_client_ip(request),
    #             user_agent=request.META.get('HTTP_USER_AGENT', ''),
    #             details={
    #                 'prescription_id': self.id,
    #                 'patient': str(self.patient),
    #                 'medication': self.medicine.description
    #             }
    #         )
    #
    #     self.save()
    #     return True
    #
    # def verify_signature(self):
    #     """Verify the digital signature"""
    #     if not self.is_signed or not self.digital_signature:
    #         self.is_valid = False
    #         self.validation_errors.append('No digital signature present')
    #         return False
    #
    #     try:
    #         signature_data = self.generate_signature_data()
    #         is_valid = self.doctor.signature_profile.verify_signature(
    #             signature_data,
    #             self.digital_signature
    #         )
    #
    #         # Verify hash matches
    #         import hashlib
    #         current_hash = hashlib.sha256(signature_data.encode()).hexdigest()
    #         hash_valid = current_hash == self.signature_hash
    #
    #         self.is_valid = is_valid and hash_valid
    #
    #         if not self.is_valid:
    #             if not is_valid:
    #                 self.validation_errors.append('Digital signature verification failed')
    #             if not hash_valid:
    #                 self.validation_errors.append('Data integrity check failed')
    #
    #         return self.is_valid
    #
    #     except Exception as e:
    #         self.is_valid = False
    #         self.validation_errors.append(f'Verification error: {str(e)}')
    #         return False
    #
    # def get_client_ip(self, request):
    #     """Get client IP address for audit logging"""
    #     x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    #     if x_forwarded_for:
    #         ip = x_forwarded_for.split(',')[0]
    #     else:
    #         ip = request.META.get('REMOTE_ADDR')
    #     return ip

    def save(self, *args, **kwargs):
        # # Auto-verify signature on save if signed
        # if self.is_signed and self.digital_signature:
        #     self.verify_signature()
        super().save(*args, **kwargs)


"""Diagnostic Codes and Diagnose Test for EHR system."""


class DiagnosisTest(models.Model):
    encounter = models.ForeignKey(Encounter, on_delete=models.CASCADE, related_name='diagnosis_tests',
                                  help_text=_("The case associated with this test."))
    doctor = models.ForeignKey('doctor.Doctor', on_delete=models.SET_NULL, null=True, related_name='diagnosis_tests',
                               help_text=_("The doctor who ordered the test."))
    report_number = models.CharField(max_length=100, unique=True,
                                     help_text=_("Unique report number for the diagnosis test."))

    age = models.CharField(max_length=10, blank=True, null=True, help_text=_("The age of the patient (optional)."))
    height = models.CharField(max_length=50, blank=True, null=True,
                              help_text=_("The height of the patient (optional)."))
    weight = models.CharField(max_length=50, blank=True, null=True,
                              help_text=_("The weight of the patient (optional)."))

    blood_pressure = models.CharField(max_length=50, blank=True, null=True,
                                      help_text=_("Blood pressure reading (optional)."))

    diagnose_test_file = models.FileField(upload_to='diagnosis_tests/', null=True, blank=True,
                                          help_text=_("Optional file containing the diagnosis test results."))

    created_at = models.DateTimeField(auto_now_add=True, help_text=_("Timestamp when the diagnosis test was created."))

    def __str__(self):
        return f"Diagnosis Report {self.report_number}"

    class Meta:
        verbose_name = _("Diagnosis Test")
        verbose_name_plural = _("Diagnosis Tests")

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return ['encounter', 'doctor', 'report_number', 'age', 'height',
                'weight', 'blood_pressure', 'diagnose_test_file']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class Diagnosis(models.Model):
    """
    Represents a diagnosis made during an encounter.
    """
    allowed_actions = ["update", "delete"]

    encounter = models.ForeignKey(Encounter, on_delete=models.CASCADE, related_name='diagnoses',
                                  help_text=_("The encounter during which the diagnosis was made."))
    doctor = models.ForeignKey('doctor.Doctor', on_delete=models.SET_NULL, null=True,
                               related_name='diagnoses', help_text=_("The doctor who made the diagnosis."))

    diagnosis_test = models.ForeignKey(DiagnosisTest, on_delete=models.SET_NULL, null=True, related_name='diagnoses',
                                       help_text=_("The diagnosis test associated with this diagnosis."))
    diagnosis_code = models.ForeignKey(MedicalCode, on_delete=models.SET_NULL, null=True, related_name='diagnoses',
                                       limit_choices_to={'code_type': 'icd10'},
                                       help_text=_("ICD-10 code for the diagnosis."))

    symptoms = models.TextField(help_text=_("Symptoms observed during the encounter."))
    notes = models.TextField(blank=True, null=True, help_text=_("Additional notes or comments about the diagnosis."))
    result = models.TextField(help_text=_("The result of the diagnosis test (e.g., 'Positive', 'Negative')."))
    diagnose_file = models.FileField(upload_to='diagnoses/', null=True, blank=True,
                                     help_text=_("Optional file containing the diagnosis report."))

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        # FIXED: Added null safety check
        test_ref = self.diagnosis_test.report_number if self.diagnosis_test else 'No Test'
        return f"Diagnosis for {test_ref}"

    class Meta:
        verbose_name = _("Diagnosis")
        verbose_name_plural = _("Diagnoses")

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return ['encounter', 'doctor', 'diagnosis_test', 'diagnosis_code', 'symptoms',
                'notes', 'result', 'diagnose_file', 'created_at']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


""" Medical Records and related models for EHR system. """


class Specialty(models.Model):
    """
    Medical specialty (e.g., Neurology, Cardiology).
    """
    allowed_actions = ["update", "delete"]
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Specialty"
        verbose_name_plural = "Specialties"

    def __str__(self):
        return self.name

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return ['name', 'description', 'created_at']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class RecordType(models.Model):
    """
    Type of medical record (e.g., Diagnosis, Medication).
    """
    allowed_actions = ["update", "delete"]
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Record Type"
        verbose_name_plural = "Record Types"

    def __str__(self):
        return self.name

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return ['name', 'description', 'created_at']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class MedicalRecord(models.Model):
    allowed_actions = ["update", "delete"]
    """
    A generic EHR entry for a patient, associated with a type and specialty.
    """
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="medical_records"
    )
    specialty = models.ForeignKey(
        Specialty,
        on_delete=models.SET_NULL,
        null=True,
        related_name="medical_records"
    )
    record_type = models.ForeignKey(
        RecordType,
        on_delete=models.SET_NULL,
        null=True,
        related_name="medical_records"
    )
    title = models.CharField(max_length=255)  # e.g., Diagnosis or Procedure name
    description = models.TextField(blank=True, null=True)
    date_performed = models.DateField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_medical_records"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Medical Record"
        verbose_name_plural = "Medical Records"
        ordering = ['-date_performed', '-created_at']

    def __str__(self):
        return f"{self.title} ({self.record_type}) for {self.patient}"

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return ['patient', 'specialty', 'record_type', 'title', 'description', 'date_performed',
                'created_by', 'created_at']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class MedicalRecordDocument(models.Model):
    allowed_actions = ["update", "delete"]

    """
    Files attached to a medical record: reports, scans, prescriptions, etc.
    """
    record = models.ForeignKey(
        MedicalRecord,
        on_delete=models.CASCADE,
        related_name="documents"
    )
    file = models.FileField(upload_to="medical_records/documents/")
    description = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="uploaded_medical_documents"
    )

    class Meta:
        verbose_name = "Medical Record Document"
        verbose_name_plural = "Medical Record Documents"

    def __str__(self):
        return f"Document for {self.record} uploaded on {self.uploaded_at.date()}"

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return ['record', 'file', 'description', 'uploaded_at', 'uploaded_by']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


""" Progress Notes and Care Plans for EHR system. """


class ProgressNote(models.Model):
    allowed_actions = ["update", "delete"]
    """
    Stores progress notes for the patient.
    """
    patient = models.ForeignKey("users.User", on_delete=models.CASCADE, related_name='progress_notes')
    encounter = models.ForeignKey(Encounter, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name='progress_notes',
                                  help_text=_("Optional encounter during which the note was created."))
    subjective = models.TextField()
    objective = models.TextField()
    assessment = models.TextField()
    plan = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Progress Note")
        verbose_name_plural = _("Progress Notes")

    def __str__(self):
        return f"SOAP Note for {self.encounter}"

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return ['patient', 'encounter', 'subjective', 'objective', 'assessment', 'plan', 'created_at', 'updated_at']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class CarePlan(models.Model):
    allowed_actions = ["update", "delete"]
    """
    Stores care plans for the patient.
    """
    patient = models.ForeignKey("users.User", on_delete=models.CASCADE, related_name='care_plans')
    encounter = models.ForeignKey(Encounter, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name='care_plans',
                                  help_text=_("Optional encounter during which the care plan was created."))
    goals = models.TextField(help_text=_("Goals of the care plan."))
    interventions = models.TextField(help_text=_("Planned interventions for achieving care goals."))
    expected_outcomes = models.TextField(help_text=_("Expected outcomes of the care plan."))
    start_date = models.DateField(help_text=_("Date the care plan starts."))
    end_date = models.DateField(null=True, blank=True, help_text=_("Date the care plan ends."))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Care Plan")
        verbose_name_plural = _("Care Plans")

    def __str__(self):
        return f"Care Plan for {self.patient} starting {self.start_date}"

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return ['patient', 'encounter', 'goals', 'interventions', 'expected_outcomes', 'start_date', 'end_date',
                'created_at']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class Allergy(models.Model):
    SEVERITY_CHOICES = (
        ('mild', 'Mild'),
        ('moderate', 'Moderate'),
        ('severe', 'Severe'),
        ('life_threatening', 'Life-Threatening'),
    )

    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='allergies')
    substance = models.ForeignKey(MedicalCode, on_delete=models.PROTECT,
                                  limit_choices_to={'category': 'allergy'})
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES)
    reaction = models.TextField()
    onset_date = models.DateField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.substance} allergy - {self.patient}"
