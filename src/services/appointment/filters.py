import django_filters

from src.services.appointment.models import Appointment
from src.services.doctor.models import Doctor
from src.services.users.models import User


class AppointmentFilter(django_filters.FilterSet):
    doctor = django_filters.ModelChoiceFilter(
        queryset=Doctor.objects.all(),
        label='Doctor',
        empty_label='Select Doctor'
    )
    patient = django_filters.ModelChoiceFilter(
        queryset=User.objects.all(),
        label='Patient',
        empty_label='Select Patient'
    )
    appointment_type = django_filters.ChoiceFilter(
        choices=Appointment.APPOINTMENT_TYPE_CHOICES,
        label='Appointment Type'
    )
    status = django_filters.ChoiceFilter(
        choices=Appointment.APPOINTMENT_CHOICES,
        label='Status'
    )

    class Meta:
        model = Appointment
        fields = ['doctor', 'patient', 'appointment_type', 'status']
