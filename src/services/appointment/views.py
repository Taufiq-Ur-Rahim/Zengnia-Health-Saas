from django.shortcuts import get_object_or_404, redirect
from django.views import View

from src.core.mixins import AjaxCRUDView
from src.services.appointment.filters import AppointmentFilter
from src.services.appointment.forms import AppointmentForm
from src.services.appointment.models import Appointment
from src.services.appointment.mixins import GenericListViewMixin, GenericDeleteViewMixin, GenericDetailViewMixin


class AppointmentListView(GenericListViewMixin):
    model = Appointment
    form_class = AppointmentForm
    filter_class = AppointmentFilter
    subscription_type = 'telemedicine'
    doctor_lookup = 'doctor__user'
    patient_lookup = 'patient'
    owner_lookup = "doctor__user__organization_memberships__organization__owned_by"


class AppointmentDetailView(GenericDetailViewMixin):
    model = Appointment
    subscription_type = 'telemedicine'
    doctor_lookup = 'doctor__user'
    patient_lookup = 'patient'
    owner_lookup = "doctor__user__organization_memberships__organization__owned_by"


class AppointmentCreateView(AjaxCRUDView):
    model = Appointment
    form_class = AppointmentForm
    subscription_type = 'telemedicine'


class AppointmentUpdateView(AjaxCRUDView):
    model = Appointment
    form_class = AppointmentForm
    subscription_type = 'telemedicine'


class AppointmentDeleteView(GenericDeleteViewMixin):
    model = Appointment
    redirect_url = "appointment:appointment_list"
