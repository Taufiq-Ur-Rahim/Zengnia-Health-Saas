# views.py
from django.core.exceptions import ValidationError
from django.views.generic import UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.contrib import messages
from django.http import HttpResponseRedirect

from .filters import PharmacistConsultationNoteFilter, AppointmentConsultationNoteFilter, AppointmentConsultationFilter, \
    PharmacistConsultationFilter
from .forms import ZoomConfigForm
from .mixins import GenericListViewMixin, GenericDeleteViewMixin
from .models import ZoomConfig, PharmacistConsultationNote, AppointmentConsultationNote, PharmacistConsultation, \
    AppointmentConsultation
from ...core.forms import get_dynamic_crispy_form
from ...core.mixins import AjaxCRUDView, AjaxDetailView


class ZoomConfigSetupView(LoginRequiredMixin, UpdateView):
    model = ZoomConfig
    form_class = ZoomConfigForm
    template_name = 'consultations/zoomconfig_setup.html'
    success_url = reverse_lazy('consultations:zoom_config_setup')

    def get_object(self):
        obj, created = ZoomConfig.objects.get_or_create(user=self.request.user)
        return obj

    def form_valid(self, form):
        try:
            form.instance.clean()
            self.object = form.save()
            messages.success(self.request, 'Zoom configuration saved successfully! Credentials validated.')
            return HttpResponseRedirect(self.get_success_url())


        except ValidationError as e:
            errors = e.message_dict if hasattr(e, "message_dict") else {"__all__": e.messages}
            for field, messages_list in errors.items():
                if field in form.fields:
                    form.add_error(field, messages_list)
                else:
                    form.add_error(None, messages_list)
            return self.form_invalid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Please correct the errors below.')
        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['config'] = self.object
        return context


class PharmacistConsultationListView(GenericListViewMixin):
    model = PharmacistConsultation
    filter_class = PharmacistConsultationFilter
    form_class = get_dynamic_crispy_form(
        model,
        fields=['meeting_id', 'start_url', 'join_url', 'status']
    )
    owner_lookup = 'pharmacist__pharmacy__user'
    pharmacist_lookup = 'pharmacist__user__organization_memberships__user'
    patient_lookup = 'patient'


class PharmacistConsultationDetailView(AjaxDetailView):
    model = PharmacistConsultation


class PharmacistConsultationUpdateView(AjaxCRUDView):
    model = PharmacistConsultation
    form_class = get_dynamic_crispy_form(
        model,
        fields=['meeting_id', 'start_url', 'join_url', 'status']
    )


class AppointmentConsultationListView(GenericListViewMixin):
    model = AppointmentConsultation
    filter_class = AppointmentConsultationFilter
    form_class = get_dynamic_crispy_form(
        model,
        fields=['meeting_id', 'start_url', 'join_url', 'status']
    )
    patient_lookup = 'patient'
    owner_lookup = 'doctor__organization__owned_by'
    doctor_lookup = 'doctor__user__organization_memberships__user'


class AppointmentConsultationDetailView(AjaxDetailView):
    model = AppointmentConsultation


class AppointmentConsultationUpdateView(AjaxCRUDView):
    model = AppointmentConsultation
    form_class = get_dynamic_crispy_form(
        model, fields=['meeting_id', 'start_url', 'join_url', 'status']
    )


class PharmacistConsultationNoteListView(GenericListViewMixin):
    model = PharmacistConsultationNote
    filter_class = PharmacistConsultationNoteFilter
    patient_lookup = 'consultation__patient'
    owner_lookup = 'consultation__pharmacist__pharmacy__user'
    pharmacist_lookup = 'consultation__pharmacist__user__organization_memberships__user'


class PharmacistConsultationNoteCreateView(AjaxCRUDView):
    model = PharmacistConsultationNote


class PharmacistConsultationNoteUpdateView(AjaxCRUDView):
    model = PharmacistConsultationNote


class PharmacistConsultationNoteDeleteView(GenericDeleteViewMixin):
    model = PharmacistConsultationNote
    redirect_url = "consultations:consultationnote_list"


class AppointmentConsultationNoteListView(GenericListViewMixin):
    model = AppointmentConsultationNote
    filter_class = AppointmentConsultationNoteFilter
    patient_lookup = 'consultation__patient'
    owner_lookup = 'consultation__doctor__organization__owned_by'
    doctor_lookup = 'consultation__doctor__user__organization_memberships__user'


class AppointmentConsultationNoteCreateView(AjaxCRUDView):
    model = AppointmentConsultationNote


class AppointmentConsultationNoteUpdateView(AjaxCRUDView):
    model = AppointmentConsultationNote


class AppointmentConsultationNoteDeleteView(GenericDeleteViewMixin):
    model = AppointmentConsultationNote
    redirect_url = "consultations:appointmentconsultationnote_list"
