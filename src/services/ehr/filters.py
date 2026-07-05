import django_filters
from django.forms import TextInput

from src.services.doctor.models import Doctor
from src.services.ehr.models import MedicalCode, Encounter, VitalSign, Prescription, Specialty, RecordType, \
    MedicalRecord, MedicalRecordDocument, ProgressNote, CarePlan, DiagnosisTest, Diagnosis
from src.services.users.models import User


class MedicalCodeFilter(django_filters.FilterSet):
    code_type = django_filters.ChoiceFilter(choices=MedicalCode.CODE_SYSTEMS, label='Code Type', widget=TextInput(
        attrs={'placeholder': 'Enter Code Type'}
    ))

    class Meta:
        model = MedicalCode
        fields = ['code_type']


class EncounterFilter(django_filters.FilterSet):
    patient = django_filters.CharFilter(field_name='patient__username', lookup_expr='icontains', label='Patient'
                                        , widget=TextInput(attrs={'placeholder': 'Enter Patient Name'})
                                        )
    doctor = django_filters.CharFilter(field_name='doctor__username', lookup_expr='icontains', label='Doctor',
                                       widget=TextInput(attrs={'placeholder': 'Enter Doctor Name'})
                                       )
    encounter_type = django_filters.ChoiceFilter(choices=Encounter._meta.get_field('encounter_type').choices,
                                                 empty_label='Select Encounter Type', )

    class Meta:
        model = Encounter
        fields = ['patient', 'doctor', 'encounter_type']


class VitalSignFilter(django_filters.FilterSet):
    encounter__patient = django_filters.CharFilter(
        field_name='encounter__patient__username',
        label='Patient',
        lookup_expr='icontains',
        widget=TextInput(attrs={'placeholder': 'Enter Patient Name'})
    )

    class Meta:
        model = VitalSign
        fields = ['encounter__patient']


class PrescriptionFilter(django_filters.FilterSet):
    patient = django_filters.CharFilter(field_name='patient__username', lookup_expr='icontains', label='Patient'
                                        , widget=TextInput(attrs={'placeholder': 'Enter Patient Name'})
                                        )
    doctor = django_filters.CharFilter(field_name='doctor__username', lookup_expr='icontains', label='Doctor',
                                       widget=TextInput(attrs={'placeholder': 'Enter Doctor Name'})
                                       )
    status = django_filters.ChoiceFilter(choices=Prescription._meta.get_field('status').choices,
                                         empty_label='Select Status')

    class Meta:
        model = Prescription
        fields = ['patient', 'doctor', 'status']


class SpecialtyFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(lookup_expr='icontains', label='Name',
                                     widget=TextInput(attrs={'placeholder': 'Enter Specialty Name'}))

    class Meta:
        model = Specialty
        fields = ['name', ]


class RecordTypeFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(lookup_expr='icontains', label='Name',
                                     widget=TextInput(attrs={'placeholder': 'Enter Record Type Name'}))

    class Meta:
        model = RecordType
        fields = ['name', ]


class MedicalRecordFilter(django_filters.FilterSet):
    patient = django_filters.CharFilter(field_name='patient__username', lookup_expr='icontains', label='Patient'
                                        , widget=TextInput(attrs={'placeholder': 'Enter Patient Name'})
                                        )
    doctor = django_filters.CharFilter(field_name='doctor__username', lookup_expr='icontains', label='Doctor',
                                       widget=TextInput(attrs={'placeholder': 'Enter Doctor Name'})
                                       )
    record_type = django_filters.CharFilter(field_name='record_type__name', lookup_expr='icontains',
                                            label='Record Type',
                                            widget=TextInput(attrs={'placeholder': 'Enter Record Type Name'})
                                            )

    class Meta:
        model = MedicalRecord
        fields = ['patient', 'specialty', 'record_type']


class MedicalRecordDocumentFilter(django_filters.FilterSet):
    uploaded_by = django_filters.CharFilter(field_name='uploaded_by__username', lookup_expr='icontains',
                                            widget=TextInput(
                                                attrs={'placeholder': 'Enter Uploaded By'}
                                            ))
    record = django_filters.CharFilter(field_name='record__title', lookup_expr='icontains',
                                       widget=TextInput(
                                           attrs={'placeholder': 'Enter Record Title'}
                                       ),
                                       )

    class Meta:
        model = MedicalRecordDocument
        fields = ['record', 'uploaded_by']


class ProgressNoteFilter(django_filters.FilterSet):
    patient = django_filters.CharFilter(field_name='patient__username', lookup_expr='icontains', label='Patient',
                                        widget=TextInput(
                                            attrs={'placeholder': 'Enter Patient Name'})
                                        )
    encounter = django_filters.NumberFilter(field_name='encounter__id'
                                            , label='Encounter'
                                            , widget=TextInput(attrs={'placeholder': 'Enter Encounter ID'})
                                            )

    class Meta:
        model = ProgressNote
        fields = ['patient', 'encounter']


class CarePlanFilter(django_filters.FilterSet):
    patient = django_filters.CharFilter(field_name='patient__username', lookup_expr='icontains', label='Patient',
                                        widget=TextInput(attrs={'placeholder': 'Enter Patient Name'})
                                        )
    start_date = django_filters.DateFilter(field_name='start_date', lookup_expr='gte',
                                           widget=TextInput(attrs={'placeholder': 'Start Date', 'type': 'date'})
                                           )
    end_date = django_filters.DateFilter(field_name='end_date', lookup_expr='lte',
                                         widget=TextInput(attrs={'placeholder': 'End Date', 'type': 'date'})
                                         )

    class Meta:
        model = CarePlan
        fields = ['patient', 'start_date', 'end_date']


class DiagnosisTestFilter(django_filters.FilterSet):
    report_number = django_filters.CharFilter(field_name='report_number', lookup_expr='icontains',
                                              label='Report Number',
                                              widget=TextInput(attrs={'placeholder': 'Enter Report Number'})
                                              )

    class Meta:
        model = DiagnosisTest
        fields = [
            'report_number', 'encounter__encounter_type'
        ]


class DiagnosisFilter(django_filters.FilterSet):
    diagnosis_test__report_number = django_filters.CharFilter(
        field_name='diagnosis_test__report_number',
        lookup_expr='icontains',
        label='Report Number',
        widget=TextInput(attrs={'placeholder': 'Enter Report Number'})
    )

    doctor = django_filters.CharFilter(
        field_name='doctor__user__full_name',  # assuming Doctor has OneToOne with User model
        lookup_expr='icontains',
        label='Doctor Name',
        widget=TextInput(attrs={'placeholder': 'Enter Doctor Name'})
    )

    result = django_filters.CharFilter(
        field_name='result',
        lookup_expr='icontains',
        label='Result',
        widget=TextInput(attrs={'placeholder': 'e.g. Positive, Negative'})
    )

    class Meta:
        model = Diagnosis
        fields = [
            'diagnosis_test__report_number',
            'doctor',
            'result',
            'diagnosis_code',
        ]
