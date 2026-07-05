import django_filters
from django import forms
from django.forms import TextInput
from src.services.doctor.models import Doctor,DoctorSpeciality



import django_filters
from django import forms
from .models import Doctor, DoctorSpeciality

class DoctorFilter(django_filters.FilterSet):
    doctor_department = django_filters.ModelChoiceFilter(
        field_name='doctor_department',
        queryset=Doctor.objects.values_list('doctor_department', flat=True).distinct(),
        label='Department',
        empty_label='Select Department',
        widget = forms.Select(attrs={'class': 'form-select', 'placeholder': 'Select Department', 'onchange': 'this.form.submit()'})
    )
    designation = django_filters.CharFilter(
        field_name='designation',
        lookup_expr='icontains',
        widget=TextInput(attrs={'placeholder': 'Search by designation'}),
        label='Designation'
    )
    qualification = django_filters.CharFilter(
        field_name='qualification',
        lookup_expr='icontains',
        widget=TextInput(attrs={'placeholder': 'Search by qualification'})
    )
    username = django_filters.CharFilter(
        field_name='user__first_name',
        lookup_expr='icontains',
        widget=TextInput(attrs={'placeholder': 'Search by name'}),
        label='Doctor Name'
    )

    class Meta:
        model = Doctor
        fields = ['doctor_department', 'designation', 'qualification']

        
class DoctorSpecialityFilter(django_filters.FilterSet):
    specialization = django_filters.CharFilter(
        field_name='specialization',
        widget=TextInput(attrs={'placeholder': 'Search by specialization'}),
        label='Specialization'
    )


class DoctorSpecialityFilter(django_filters.FilterSet):
    speciality = django_filters.ChoiceFilter(
        label='Speciality',
        method='filter_by_speciality',
        widget=forms.Select(attrs={
            'class': 'form-select',
            'onchange': 'this.form.submit()',
           
        })
    )

    class Meta:
        model = Doctor
        fields = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        specialities = DoctorSpeciality.objects.values_list('speciality', flat=True).distinct()
        self.filters['speciality'].field.choices = [] + [(s, s) for s in specialities]

    def filter_by_speciality(self, queryset, name, value):
        doctor_ids = DoctorSpeciality.objects.filter(speciality=value).values_list('doctor_id', flat=True)
        return queryset.filter(id__in=doctor_ids)
