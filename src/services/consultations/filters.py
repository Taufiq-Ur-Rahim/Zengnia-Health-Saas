import django_filters
from django import forms

from src.services.consultations.models import PharmacistConsultationNote, AppointmentConsultationNote, \
    AppointmentConsultation, PharmacistConsultation
from src.services.telepharmacy.models import Pharmacist


class PharmacistConsultationNoteFilter(django_filters.FilterSet):
    consultation = django_filters.CharFilter(
        field_name='consultation__id',
        lookup_expr='icontains',
        label='Consultation ID',
        widget=forms.TextInput(attrs={
            'placeholder': 'Search Consultation ID'
        })
    )

    class Meta:
        model = PharmacistConsultationNote
        fields = ['consultation', ]


class AppointmentConsultationNoteFilter(django_filters.FilterSet):
    consultation = django_filters.CharFilter(
        field_name='consultation__id',
        lookup_expr='icontains',
        label='Consultation ID',
        widget=forms.TextInput(attrs={
            'placeholder': 'Search Consultation ID'
        })
    )

    class Meta:
        model = AppointmentConsultationNote
        fields = ['consultation', ]


class AppointmentConsultationFilter(django_filters.FilterSet):
    patient = django_filters.CharFilter(
        field_name='patient__full_name',
        lookup_expr='icontains',
        label='Patient',
        widget=forms.TextInput(attrs={
            'placeholder': 'Search Patient'
        })
    )
    status = django_filters.ChoiceFilter(
        choices=AppointmentConsultation.STATUS_CHOICES,
        empty_label="Select Status",
        label='Status'
    )

    class Meta:
        model = AppointmentConsultation
        fields = ['patient', 'status']


class PharmacistConsultationFilter(django_filters.FilterSet):
    patient = django_filters.CharFilter(
        field_name='patient__full_name',
        lookup_expr='icontains',
        label='Patient',
        widget=forms.TextInput(attrs={
            'placeholder': 'Search Patient'
        })
    )
    status = django_filters.ChoiceFilter(
        choices=PharmacistConsultation.STATUS_CHOICES,
        empty_label="Select Status",
        label='Status'
    )

    class Meta:
        model = PharmacistConsultation
        fields = ['patient', 'status']
