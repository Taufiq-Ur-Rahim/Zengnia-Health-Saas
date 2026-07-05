from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column
from .models import Appointment


class AppointmentForm(forms.ModelForm):
    appointment_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        label="Appointment Date"
    )
    start_time = forms.TimeField(
        widget=forms.TimeInput(attrs={'type': 'time'}),
        label="Start Time"
    )
    end_time = forms.TimeField(
        widget=forms.TimeInput(attrs={'type': 'time'}),
        label="End Time"
    )

    class Meta:
        model = Appointment
        fields = [
            'doctor', 'patient', 'appointment_type', 'appointment_date',
            'start_time', 'end_time', 'description', 'is_active'
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_class = "row g-3"
        self.helper.label_class = "form-label"
        self.helper.layout = Layout(
            Row(
                Column('doctor', css_class='col-md-6'),
                Column('patient', css_class='col-md-6'),
            ),
            Row(
                Column('appointment_type', css_class='col-md-6'),
                Column('appointment_date', css_class='col-md-6'),
            ),
            Row(
                Column('start_time', css_class='col-md-6'),
                Column('end_time', css_class='col-md-6'),
            ),
            Row(
                Column('description', css_class='col-md-12'),
            ),
            Row(
                Column('is_active', css_class='col-md-6 mt-4'),
            ),
        )
