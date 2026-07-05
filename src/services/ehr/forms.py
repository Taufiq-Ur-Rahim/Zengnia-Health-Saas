from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column

from src.core.forms import get_dynamic_crispy_form
from src.services.ehr.models import MedicalCode, Encounter, VitalSign, Prescription, Specialty, RecordType, \
    MedicalRecord, MedicalRecordDocument, ProgressNote, CarePlan, Diagnosis, DiagnosisTest


class MedicalCodeForm(forms.ModelForm):
    effective_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        label="Effective Date"
    )

    class Meta:
        model = MedicalCode
        fields = ['code', 'description', 'code_type', 'effective_date']

        help_texts = {
            'code': 'Enter the medical code.',
            'description': 'Enter a description for the medical code.',
            'code_type': 'Select the type of medical code.',
            'effective_date': 'Select the effective date of the code.'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_class = "row g-3"
        self.helper.label_class = "form-label"
        self.helper.layout = Layout(
            Row(
                Column('code', css_class='col-md-6'),
                Column('code_type', css_class='col-md-6')
            ),
            Row(
                Column('description', css_class='col-md-12')
            ),
            Row(
                Column('effective_date', css_class='col-md-6')
            ),
        )


class EncounterForm(forms.ModelForm):
    class Meta:
        model = Encounter
        fields = ['patient', 'appointment', 'doctor', 'encounter_type', 'reason_for_visit', 'notes']

        help_texts = {
            'patient': 'Select the patient for the encounter.',
            'doctor': 'Select the doctor for the encounter.',
            'appointment': 'Select the appointment associated with the encounter.',
            'encounter_type': 'Select the type of encounter.',
            'reason_for_visit': 'Enter the reason for the visit.',
            'notes': 'Enter any additional notes for the encounter.'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_class = "row g-3"
        self.helper.label_class = "form-label"
        self.helper.layout = Layout(
            Row(Column('patient', css_class='col-md-6'),
                Column('doctor', css_class='col-md-6')),
            Row(Column('appointment', css_class='col-md-6'),
                Column('encounter_type', css_class='col-md-6')),
            Row(Column('reason_for_visit', css_class='col-md-12')),
            Row(Column('notes', css_class='col-md-12')),
        )


class VitalSignForm(forms.ModelForm):
    class Meta:
        model = VitalSign
        fields = [
            'encounter', 'temperature_c', 'heart_rate',
            'blood_pressure_systolic', 'blood_pressure_diastolic',
            'respiratory_rate', 'oxygen_saturation', 'weight_kg', 'height_cm'
        ]

        help_texts = {
            'encounter': 'Select the encounter associated with these vital signs.',
            'temperature_c': 'Enter the temperature in Celsius.',
            'heart_rate': 'Enter the heart rate in beats per minute.',
            'blood_pressure_systolic': 'Enter the systolic blood pressure.',
            'blood_pressure_diastolic': 'Enter the diastolic blood pressure.',
            'respiratory_rate': 'Enter the respiratory rate in breaths per minute.',
            'oxygen_saturation': 'Enter the oxygen saturation percentage.',
            'weight_kg': 'Enter the weight in kilograms.',
            'height_cm': 'Enter the height in centimeters.'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_class = "row g-3"
        self.helper.label_class = "form-label"
        self.helper.layout = Layout(
            Row(Column('encounter', css_class='col-md-6'),
                Column('temperature_c', css_class='col-md-6'),
                Column('heart_rate', css_class='col-md-6'),
                Column('respiratory_rate', css_class='col-md-6')
                ),
            Row(Column('blood_pressure_systolic', css_class='col-md-6'),
                Column('blood_pressure_diastolic', css_class='col-md-6')),
            Row(Column('oxygen_saturation', css_class='col-md-6'),
                Column('weight_kg', css_class='col-md-3'),
                Column('height_cm', css_class='col-md-3')),
        )


class PrescriptionForm(forms.ModelForm):
    class Meta:
        model = Prescription
        fields = [
            'patient', 'encounter',
            'medicine', 'dosage', 'frequency', 'duration',
            'notes', 'status', 'note'
        ]
        help_texts = {
            'patient': 'Select the patient for whom the prescription is being created.',
            'encounter': 'Select the encounter associated with this prescription.',
            'medicine': 'Enter the name of the medicine being prescribed.',
            'dosage': 'Enter the dosage of the medicine.',
            'frequency': 'Enter how often the medicine should be taken.',
            'duration': 'Enter how long the medicine should be taken.',
            'notes': 'Enter any additional notes related to the prescription.',
            'status': 'Select the status of the prescription.',
            'note': 'Enter any additional notes.'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_class = "row g-3"
        self.helper.label_class = "form-label"
        self.helper.layout = Layout(
            Row(Column('patient', css_class='col-md-12'),
                ),
            Row(Column('encounter', css_class='col-md-6'),
                Column('status', css_class='col-md-6')),
            Row(Column('medicine', css_class='col-md-6'),
                Column('dosage', css_class='col-md-6')),
            Row(Column('frequency', css_class='col-md-6'),
                Column('duration', css_class='col-md-6')),
            Row(Column('notes', css_class='col-md-12')),
            Row(Column('note', css_class='col-md-12')),
        )


class SpecialtyForm(forms.ModelForm):
    class Meta:
        model = Specialty
        fields = ['name', 'description']
        help_texts = {
            'name': 'Enter the name of the specialty.',
            'description': 'Enter a description of the specialty.'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_class = "row g-3"
        self.helper.label_class = "form-label"
        self.helper.layout = Layout(
            Row(Column('name', css_class='col-md-6')),
            Row(Column('description', css_class='col-md-12')),
        )


class RecordTypeForm(forms.ModelForm):
    class Meta:
        model = RecordType
        fields = ['name', 'description']

        help_texts = {
            'name': 'Enter the name of the record type.',
            'description': 'Enter a description of the record type.'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_class = "row g-3"
        self.helper.label_class = "form-label"
        self.helper.layout = Layout(
            Row(Column('name', css_class='col-md-6')),
            Row(Column('description', css_class='col-md-12')),
        )


class MedicalRecordForm(forms.ModelForm):
    date_performed = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        label="Date Performed"
    )

    class Meta:
        model = MedicalRecord
        fields = [
            'specialty', 'record_type',
            'title', 'description', 'date_performed'
        ]
        help_texts = {
            'specialty': 'Select the specialty related to the record.',
            'record_type': 'Select the type of medical record.',
            'title': 'Enter a title for the medical record.',
            'description': 'Enter a description of the medical record.',
            'date_performed': 'Select the date when the record was performed.'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_class = "row g-3"
        self.helper.label_class = "form-label"
        self.helper.layout = Layout(
            Row(Column('title', css_class='col-md-12')),
            Row(
                Column('record_type', css_class='col-md-6'),
                Column('specialty', css_class='col-md-6'),
            ),
            Row(
                Column('date_performed', css_class='col-md-12')),
            Row(Column('description', css_class='col-md-12')),
        )


class MedicalRecordDocumentForm(forms.ModelForm):
    class Meta:
        model = MedicalRecordDocument
        fields = ['record', 'file', 'description']

        help_texts = {
            'record': 'Select the medical record to which this document belongs.',
            'file': 'Upload the document file.',
            'description': 'Enter a description of the document.'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_class = "row g-3"
        self.helper.label_class = "form-label"
        self.helper.layout = Layout(
            Row(Column('record', css_class='col-md-6')),
            Row(Column('file', css_class='col-md-12')),
            Row(Column('description', css_class='col-md-12')),
        )


class ProgressNoteForm(forms.ModelForm):
    class Meta:
        model = ProgressNote
        fields = ['patient', 'encounter', 'subjective', 'objective', 'assessment', 'plan']

        help_texts = {
            'patient': 'Select the patient for whom the progress note is created.',
            'encounter': 'Select the encounter associated with this progress note.',
            'subjective': 'Enter the subjective findings.',
            'objective': 'Enter the objective findings.',
            'assessment': 'Enter the assessment of the patient.',
            'plan': 'Enter the plan for the patient.'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_class = "row g-3"
        self.helper.label_class = "form-label"
        self.helper.layout = Layout(
            Row(Column('patient', css_class='col-md-6'),
                Column('encounter', css_class='col-md-6')),
            Row(Column('subjective', css_class='col-md-12')),
            Row(Column('objective', css_class='col-md-12')),
            Row(Column('assessment', css_class='col-md-12')),
            Row(Column('plan', css_class='col-md-12')),
        )


class CarePlanForm(forms.ModelForm):
    class Meta:
        model = CarePlan
        fields = ['patient', 'encounter', 'goals', 'interventions', 'expected_outcomes', 'start_date', 'end_date']

        help_texts = {
            'patient': 'Select the patient for whom the care plan is created.',
            'encounter': 'Select the encounter associated with this care plan.',
            'goals': 'Enter the goals of the care plan.',
            'interventions': 'Enter the interventions planned.',
            'expected_outcomes': 'Enter the expected outcomes of the care plan.',
            'start_date': 'Select the start date of the care plan.',
            'end_date': 'Select the end date of the care plan.'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_class = "row g-3"
        self.helper.label_class = "form-label"
        self.helper.layout = Layout(
            Row(Column('patient', css_class='col-md-6'),
                Column('encounter', css_class='col-md-6')),
            Row(Column('goals', css_class='col-md-12')),
            Row(Column('interventions', css_class='col-md-12')),
            Row(Column('expected_outcomes', css_class='col-md-12')),
            Row(Column('start_date', css_class='col-md-6'),
                Column('end_date', css_class='col-md-6')),
        )


DiagnosisTestForm = get_dynamic_crispy_form(
    DiagnosisTest,
    column_classes={
        'encounter': 'col-md-6 mb-3',
        'doctor': 'col-md-6 mb-3',
        'report_number': 'col-md-6 mb-3',
        'age': 'col-md-6 mb-3',
        'height': 'col-md-6 mb-3',
        'weight': 'col-md-6 mb-3',
        'blood_pressure': 'col-md-6 mb-3',
        'diagnose_test_file': 'col-md-6 mb-3'
    }
)
DiagnosisForm = get_dynamic_crispy_form(
    Diagnosis,
    column_classes={
        'encounter': 'col-md-6 mb-3',
        'doctor': 'col-md-6 mb-3',
        'diagnosis_test': 'col-md-6 mb-3',
        'diagnosis_code': 'col-md-6 mb-3',
    }
)
