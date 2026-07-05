from django import forms
from django.contrib.auth.forms import BaseUserCreationForm
from django.forms import inlineformset_factory
from django.utils import timezone

from src.services.consultations.models import PharmacistConsultation
from src.services.telepharmacy.models import Pharmacy, PharmacyTiming, PharmacistAvailability, Pharmacist, \
    PharmacistBreak, PharmacistHoliday
from src.services.users.models import User


class PharmacyForm(forms.ModelForm):
    """Form for Pharmacy model"""

    class Meta:
        model = Pharmacy
        fields = ['id', 'name', 'country', 'state', 'city', 'address', 'phone', 'license_number', 'pharmacy_type']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'license_number': forms.TextInput(attrs={'class': 'form-control'}),
            'pharmacy_type': forms.Select(attrs={'class': 'form-control'}),
            # 'timezone': forms.Select(attrs={'class': 'form-control'}),
        }


PharmacyTimingFormSet = inlineformset_factory(
    Pharmacy,
    PharmacyTiming,
    fields=('day_of_week', 'open_time', 'close_time', 'is_closed'),
    extra=0,
    can_delete=False,
    widgets={
        'day_of_week': forms.Select(choices=PharmacyTiming.DAYS_OF_WEEK),
        'open_time': forms.TimeInput(attrs={'type': 'time'}),
        'close_time': forms.TimeInput(attrs={'type': 'time'}),
    }
)


class UserCreationForm(forms.ModelForm):
    gender = forms.ChoiceField(choices=[('male', 'Male'), ('female', 'Female'), ('other', 'Other')], required=False)
    date_of_birth = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    profile_image = forms.ImageField(required=False)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'email', 'phone_number',
                  'gender', 'date_of_birth', 'profile_image']


class PharmacistForm(forms.ModelForm):
    class Meta:
        model = Pharmacist
        fields = ['license_number', 'appointment_duration', 'buffer_time']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'user' in self.fields:
            self.fields.pop('user')


class PharmacistAvailabilityForm(forms.ModelForm):
    class Meta:
        model = PharmacistAvailability
        fields = ['day_of_week', 'start_time', 'end_time', 'is_available']

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get("start_time")
        end = cleaned_data.get("end_time")
        available = cleaned_data.get("is_available", True)

        if available:
            # If only one time is provided
            if start and not end:
                self.add_error("end_time", "End time is required when start time is provided.")
            if end and not start:
                self.add_error("start_time", "Start time is required when end time is provided.")

            # If both times provided, validate order
            if start and end:
                if isinstance(start, str) or isinstance(end, str):
                    # Let Django's parsing handle invalid types
                    return cleaned_data
                if start >= end:
                    self.add_error("end_time", "End time must be after start time.")

        return cleaned_data


class PharmacistBreakForm(forms.ModelForm):
    class Meta:
        model = PharmacistBreak
        fields = ['start_time', 'end_time', 'description']

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get("start_time")
        end = cleaned_data.get("end_time")

        # If only one is provided, add error to missing field
        if start and not end:
            self.add_error("end_time", "Please provide an end time for the break.")
        if end and not start:
            self.add_error("start_time", "Please provide a start time for the break.")

        # If both are provided, validate order
        if start and end and start >= end:
            self.add_error("end_time", "Break end time must be after start time.")

        return cleaned_data


class PharmacistHolidayForm(forms.ModelForm):
    class Meta:
        model = PharmacistHoliday
        fields = ['start_date', 'end_date', 'reason']

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get("start_date")
        end = cleaned_data.get("end_date")

        # If only one is provided, add error to missing field
        if start and not end:
            self.add_error("end_date", "Please provide an end date for the holiday.")
        if end and not start:
            self.add_error("start_date", "Please provide a start date for the holiday.")

        # If both are provided, validate order
        if start and end and start > end:
            self.add_error("end_date", "Holiday end date must be on or after start date.")

        return cleaned_data


AvailabilityFormSet = inlineformset_factory(
    Pharmacist,
    PharmacistAvailability,
    form=PharmacistAvailabilityForm,  # 👈 use custom form
    fields=('day_of_week', 'start_time', 'end_time', 'is_available'),
    extra=0,
    can_delete=False,
    widgets={
        'day_of_week': forms.Select(choices=PharmacyTiming.DAYS_OF_WEEK),
        'start_time': forms.TimeInput(attrs={'type': 'time'}),
        'end_time': forms.TimeInput(attrs={'type': 'time'}),
    }
)

BreakFormSet = inlineformset_factory(
    Pharmacist,
    PharmacistBreak,
    form=PharmacistBreakForm,  # 👈 use custom form
    fields=('start_time', 'end_time', 'description'),
    extra=1,
    can_delete=True,
    widgets={
        'start_time': forms.TimeInput(attrs={'type': 'time'}),
        'end_time': forms.TimeInput(attrs={'type': 'time'}),
    }
)

HolidayFormSet = inlineformset_factory(
    Pharmacist,
    PharmacistHoliday,
    form=PharmacistHolidayForm,  # 👈 use custom form
    fields=('start_date', 'end_date', 'reason'),
    extra=1,
    can_delete=True,
    widgets={
        'start_date': forms.DateInput(attrs={'type': 'date'}),
        'end_date': forms.DateInput(attrs={'type': 'date'}),
    }
)


class ConsultationCreateForm(forms.ModelForm):
    class Meta:
        model = PharmacistConsultation
        fields = ['consultation_type', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Optional notes'}),
            'consultation_type': forms.Select(attrs={'class': 'form-select'}),
        }
