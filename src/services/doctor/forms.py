from dataclasses import fields

from django import forms
from django.forms import inlineformset_factory

from src.core.forms import get_dynamic_crispy_form
from src.services.doctor.models import Doctor, DoctorAvailability, DoctorBreak, DoctorHoliday, DoctorExperience, \
    DoctorSpeciality, DoctorServices, DoctorAward, DoctorClinic, ClinicTiming
from src.services.users.models import User
from crispy_forms.bootstrap import FormActions
from crispy_forms.layout import Div, Layout, Column, Field, HTML, Submit, Button
from django import forms
from django.forms import DateInput, DateTimeInput
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Column, Submit, HTML


class Row(Div):
    css_class = "row"


class UserForm(forms.ModelForm):
    date_of_birth = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'email', 'profile_image', 'phone_number', 'gender',
                  'date_of_birth']

        help_texts = {
            'first_name': 'Enter the first name of the user.',
            'last_name': 'Enter the last name of the user.',
            'email': 'Enter a valid email address.',
            'profile_image': 'Upload a profile image.',
            'phone_number': 'Enter a valid phone number.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_class = "row g-3"
        self.helper.label_class = "form-label"
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Row(
                Column('first_name', css_class='col-md-6'),
                Column('last_name', css_class='col-md-6'),
            ),
            Row(
                Column('profile_image', css_class='col-md-12'),
                Column('email', css_class='col-md-4'),
                Column('username', css_class='col-md-4'),
                Column('phone_number', css_class='col-md-4'),
            ),
            Row(
                Column('gender', css_class='col-md-6'),
                Column('date_of_birth', css_class='col-md-6'),
            ),
        )


class DoctorForm(forms.ModelForm):
    class Meta:
        model = Doctor
        fields = [
            'doctor_department', 'designation', 'qualification', 'blood_group', 'experience',
            'specialist', 'appointment_fee', 'description', 'is_active'
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_class = "row g-3"
        self.helper.label_class = "form-label"
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Row(
                Column('doctor_department', css_class='col-md-6'),
                Column('designation', css_class='col-md-6'),
            ),
            Row(
                Column('qualification', css_class='col-md-6'),
                Column('blood_group', css_class='col-md-6'),
            ),
            Row(
                Column('experience', css_class='col-md-6'),
                Column('specialist', css_class='col-md-6'),
            ),
            Row(
                Column('appointment_fee', css_class='col-md-6'),
                Column('description', css_class='col-md-12'),
            ),
            Row(
                Column('is_active', css_class='col-md-12'),
            ),
        )


DoctorAvailabilityForm = get_dynamic_crispy_form(
    DoctorAvailability,
    fields=['per_patient_time', 'day_of_week', 'start_time', 'end_time']
)

DoctorBreakForm = get_dynamic_crispy_form(
    DoctorBreak,
    fields=['type', 'date', 'start_time', 'end_time']
)

DoctorHolidayForm = get_dynamic_crispy_form(
    DoctorHoliday,
    fields=['date', 'reason']
)

DoctorExperienceForm = get_dynamic_crispy_form(
    DoctorExperience,
    fields=['thumbnail_image', 'organization', 'designation', 'start_date', 'end_date', 'description']
)

DoctorSpecialityForm = get_dynamic_crispy_form(
    DoctorSpeciality,
    fields=['speciality', 'is_available']
)

DoctorServicesForm = get_dynamic_crispy_form(
    DoctorServices,
    fields=['speciality', 'service_name', 'description', 'price', 'duration_minutes', 'is_active']
)

DoctorAwardForm = get_dynamic_crispy_form(
    DoctorAward,
    fields=['title', 'description', 'date_received']
)

DoctorClinicForm = get_dynamic_crispy_form(
    DoctorClinic,
    fields=['clinic_name', 'country', 'city', 'address', 'latitude', 'longitude', 'fee']
)

ClinicTimingForm = get_dynamic_crispy_form(
    ClinicTiming,
    fields=['day', 'start_time', 'end_time']
)