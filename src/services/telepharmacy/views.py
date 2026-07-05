from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import stripe
from django import forms
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models import Q
from django.http import HttpResponseRedirect, JsonResponse, HttpResponseServerError, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.template import loader
from django.urls import reverse_lazy, reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.views.generic import DetailView, UpdateView, ListView, TemplateView, RedirectView
from rest_framework.decorators import api_view
from rest_framework.response import Response

from src.core.forms import get_dynamic_crispy_form
from src.core.mixins import AjaxCRUDView
from src.services.ehr.models import Prescription, Encounter
from src.services.telepharmacy.bll import create_prescription_order_from_request, generate_available_slots
from src.services.telepharmacy.filters import DrugCategoryFilter, DrugInventoryFilter, PrescriptionRequestFilter, \
    PrescriptionOrderFilter, PrescriptionRefillRequestFilter, BillingTransactionFilter, \
    PrescriptionShipmentFilter, PharmacistFilter, PharmacyFilter
from src.services.telepharmacy.mixins import GenericListViewMixin, GenericDeleteViewMixin, GenericDetailViewMixin, \
    GenericUpdateViewMixin
from src.services.telepharmacy.models import DrugCategory, DrugInventory, PrescriptionRequest, \
    PrescriptionOrder, PrescriptionRefillRequest, BillingTransaction, PrescriptionShipment, PrescriptionRequestItem, \
    Pharmacy, PharmacistHoliday
from django.views.generic import UpdateView, CreateView, DetailView
from .forms import PharmacyForm, PharmacyTimingFormSet, AvailabilityFormSet, BreakFormSet, HolidayFormSet, \
    PharmacistAvailabilityForm, ConsultationCreateForm
import random
import string
from django.core.mail import send_mail
from django.conf import settings
from django.views.generic import UpdateView, CreateView
from django.forms import inlineformset_factory, modelformset_factory
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.shortcuts import get_object_or_404
from django.contrib import messages

from .helpers import compute_available_slots
from .models import Pharmacy, PharmacyTiming, Pharmacist, PharmacistAvailability, PharmacistTimeSlot, PharmacistBreak
from .forms import PharmacistForm, UserCreationForm
from ..billing.models import Invoice, Payment
from ..consultations.bll import create_zoom_meeting, get_valid_zoom_token
from ..consultations.models import PharmacistConsultation, ZoomConfig
from ..finance.bll import calculate_order_amounts_and_charges_on_completion
from ..organization.models import OrganizationMember


class PharmacyListView(GenericListViewMixin):
    model = Pharmacist
    filter_class = PharmacistFilter
    owner_lookup = 'pharmacy__user__organization__owned_by'


class PharmacySetupView(LoginRequiredMixin, UpdateView):
    model = Pharmacy
    form_class = PharmacyForm
    template_name = 'telepharmacy/account_setup.html'
    success_url = reverse_lazy('telepharmacy:pharmacy_setup')

    def get_object(self):
        # Get or create pharmacy for the current user
        if not self.request.user.role == "owner":
            template = loader.get_template('403.html')
            return HttpResponse(template.render({}, self.request), status=403)
        obj, created = Pharmacy.objects.get_or_create(user=self.request.user)
        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        if self.request.POST:
            context['timing_formset'] = PharmacyTimingFormSet(
                self.request.POST,
                instance=self.object,
                prefix='timings'
            )
        else:
            if self.object.timings.count() == 0:
                self.create_default_timings()

            context['timing_formset'] = PharmacyTimingFormSet(
                instance=self.object,
                prefix='timings'
            )

        return context

    def form_valid(self, form):
        context = self.get_context_data()
        timing_formset = context['timing_formset']

        if form.is_valid() and timing_formset.is_valid():
            self.object = form.save()

            # Save formset → will update existing + create new if needed
            timing_formset.instance = self.object
            timing_formset.save()

            messages.success(self.request, 'Pharmacy information updated successfully!')
            return HttpResponseRedirect(self.get_success_url())

        # Debugging path
        messages.error(self.request, "There were errors in your form. Please check and try again.")
        return self.render_to_response(self.get_context_data(form=form))

    def create_default_timings(self):
        # Create default timing entries for all days of the week if not already present
        for day in range(7):
            PharmacyTiming.objects.get_or_create(
                pharmacy=self.object,
                day_of_week=day,
                defaults={
                    "open_time": "09:00",
                    "close_time": "17:00",
                    "is_closed": (day >= 5)  # weekends closed
                }
            )


class PharmacistManageView(LoginRequiredMixin, UpdateView):
    model = Pharmacist
    form_class = PharmacistForm
    template_name = 'telepharmacy/pharmacist_form.html'

    def get_object(self):
        if not self.request.user.role == "owner":
            template = loader.get_template('403.html')
            return HttpResponse(template.render({}, self.request), status=403)
        if 'pk' in self.kwargs:
            return get_object_or_404(Pharmacist, pk=self.kwargs['pk'], pharmacy__user=self.request.user)
        return None

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        pharmacy = get_object_or_404(Pharmacy, user=self.request.user)

        # Add / Update User Form
        if self.request.POST:
            if self.object:
                # Editing existing pharmacist → bind data to existing user
                context['user_form'] = UserCreationForm(
                    self.request.POST,
                    self.request.FILES,
                    instance=self.object.user
                )
            else:
                # Creating new pharmacist
                context['user_form'] = UserCreationForm(
                    self.request.POST,
                    self.request.FILES
                )
        else:
            if self.object:
                # Editing existing pharmacist → prefill user form with existing data
                context['user_form'] = UserCreationForm(instance=self.object.user)
            else:
                # Creating new pharmacist
                context['user_form'] = UserCreationForm()

        # --- availability formset (unchanged) ---
        if self.request.POST:
            context['availability_formset'] = AvailabilityFormSet(
                self.request.POST,
                instance=self.object,
                prefix='availability'
            )
        else:
            if self.object:
                if self.object.availabilities.count() == 0:
                    self.create_default_availability(self.object)
                context['availability_formset'] = AvailabilityFormSet(
                    instance=self.object,
                    prefix='availability'
                )
            else:
                initial_availability = [
                    {
                        'day_of_week': day,
                        'start_time': '09:00',
                        'end_time': '17:00',
                        'is_available': (day < 5)
                    } for day in range(7)
                ]
                InitialAvailabilityFormSet = inlineformset_factory(
                    Pharmacist,
                    PharmacistAvailability,
                    form=PharmacistAvailabilityForm,
                    fields=('day_of_week', 'start_time', 'end_time', 'is_available'),
                    extra=7,
                    can_delete=False,
                    widgets={
                        'day_of_week': forms.Select(choices=PharmacyTiming.DAYS_OF_WEEK),
                        'start_time': forms.TimeInput(attrs={'type': 'time'}),
                        'end_time': forms.TimeInput(attrs={'type': 'time'}),
                    }
                )
                context['availability_formset'] = InitialAvailabilityFormSet(
                    prefix='availability',
                    initial=initial_availability
                )

        # --- break & holiday formsets (unchanged) ---
        if self.request.POST:
            context['break_formset'] = BreakFormSet(
                self.request.POST, instance=self.object, prefix='breaks'
            )
            context['holiday_formset'] = HolidayFormSet(
                self.request.POST, instance=self.object, prefix='holidays'
            )
        else:
            context['break_formset'] = BreakFormSet(
                instance=self.object if self.object else None,
                prefix='breaks'
            )
            context['holiday_formset'] = HolidayFormSet(
                instance=self.object if self.object else None,
                prefix='holidays'
            )

        return context

    def form_valid(self, form):
        context = self.get_context_data()
        availability_formset = context['availability_formset']
        break_formset = context['break_formset']
        holiday_formset = context['holiday_formset']
        user_form = context['user_form']

        # Validate user_form always (both add & edit)
        if not user_form.is_valid():
            return self.render_to_response(self.get_context_data(form=form))

        formsets_valid = (
                availability_formset.is_valid() and
                break_formset.is_valid() and
                holiday_formset.is_valid()
        )

        if formsets_valid and form.is_valid():
            pharmacist = form.save(commit=False)

            # --- New Pharmacist ---
            if not pharmacist.pk:
                user = user_form.save(commit=False)
                password = self.generate_random_password()
                user.set_password(password)
                user.role = "pharmacist"
                user.is_organizational = True

                user.save()

                pharmacy = get_object_or_404(Pharmacy, user=self.request.user)
                pharmacist.user = user
                pharmacist.pharmacy = pharmacy
                pharmacist.save()
                OrganizationMember.objects.get_or_create(organization=self.request.user.get_organization(), user=user,
                                                         role='pharmacist')
                self.send_credentials_email(user, password)

            # --- Existing Pharmacist (update) ---
            else:
                user = user_form.save(commit=False)
                # Keep same password → don't call set_password if not changed
                if not user_form.cleaned_data.get("password1"):
                    user.password = self.object.user.password
                user.save()

            pharmacist.save()

            availability_formset.instance = pharmacist
            availability_formset.save()
            break_formset.instance = pharmacist
            break_formset.save()
            holiday_formset.instance = pharmacist
            holiday_formset.save()

            messages.success(self.request, "Pharmacist information saved successfully!")
            return HttpResponseRedirect(self.get_success_url())
        return self.render_to_response(self.get_context_data(form=form))

    def create_default_availability(self, pharmacist):
        """Create default availability entries for all days of the week"""
        for day in range(7):
            PharmacistAvailability.objects.get_or_create(
                pharmacist=pharmacist,
                day_of_week=day,
                defaults={
                    "start_time": "09:00",
                    "end_time": "17:00",
                    "is_available": (day < 5)  # Available on weekdays
                }
            )

    def generate_random_password(self, length=12):
        """Generate a random password with letters, digits, and special characters"""
        characters = string.ascii_letters + string.digits + string.punctuation
        return ''.join(random.choice(characters) for i in range(length))

    def send_credentials_email(self, user, password):
        """Send email with login credentials to the new user"""
        subject = 'Your Pharmacist Account Credentials'
        message = f"""
        Hello {user.first_name} {user.last_name},

        Your pharmacist account has been created successfully.

        Login Details:
        Username: {user.username}
        Password: {password}
        Email: {user.email}

        Please login and change your password after first login.

        Best regards,
        Pharmacy Management Team
        """

        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            fail_silently=False,
        )

    def get_success_url(self):
        return reverse_lazy('telepharmacy:pharmacist_list')  # Pharmacist Detail View


class PharmacistDetailView(GenericDetailViewMixin):
    model = Pharmacist
    template_name = 'telepharmacy/pharmacist_detail.html'
    owner_lookup = 'pharmacy__user__organization__owned_by'


class DrugCategoryListView(GenericListViewMixin):
    model = DrugCategory
    filter_class = DrugCategoryFilter
    owner_lookup = 'pharmacy__user'
    pharmacist_lookup = 'pharmacy__user__organization__members__user'
    form_class = get_dynamic_crispy_form(model, exclude=['pharmacy'])


class DrugCategoryCreateView(AjaxCRUDView):
    model = DrugCategory
    form_class = get_dynamic_crispy_form(model, exclude=['pharmacy'])

    def post_additional_data(self, instance):
        instance.pharmacy = self.request.user.get_org_owner().pharmacy
        print(f"[DEBUG] Pharmacy set to: {instance.pharmacy}")


class DrugCategoryUpdateView(AjaxCRUDView):
    model = DrugCategory
    form_class = get_dynamic_crispy_form(model, exclude=['pharmacy'])

    def post_additional_data(self, instance):
        instance.pharmacy = self.request.user.get_org_owner().pharmacy


class DrugCategoryDeleteView(GenericDeleteViewMixin):
    model = DrugCategory
    redirect_url = "telepharmacy:drugcategory_list"


class DrugInventoryListView(GenericListViewMixin):
    model = DrugInventory
    filter_class = DrugInventoryFilter
    owner_lookup = 'pharmacy__user'
    pharmacist_lookup = 'pharmacy__user__organization__members__user'
    form_class = get_dynamic_crispy_form(model, exclude=['pharmacy'])


class DrugInventoryCreateView(AjaxCRUDView):
    model = DrugInventory
    form_class = get_dynamic_crispy_form(model, exclude=['pharmacy'])

    def post_additional_data(self, instance):
        instance.pharmacy = self.request.user.get_org_owner().pharmacy


class DrugInventoryUpdateView(AjaxCRUDView):
    model = DrugInventory
    form_class = get_dynamic_crispy_form(model, exclude=['pharmacy'])

    def post_additional_data(self, instance):
        instance.pharmacy = self.request.user.get_org_owner().pharmacy


class DrugInventoryDeleteView(GenericDeleteViewMixin):
    model = DrugInventory
    redirect_url = "telepharmacy:druginventory_list"


class PharmacyPrescriptionRequestListView(GenericListViewMixin):
    """List view for pharmacy to see all prescription requests"""
    model = PrescriptionRequest
    template_name = 'telepharmacy/pharmacyprescriptionrequest_list.html'
    context_object_name = 'prescription_requests'
    filter_class = PrescriptionRequestFilter
    pharmacist_lookup = 'pharmacy__user__organization__members__user'
    owner_lookup = 'pharmacy__user'


class PharmacyPrescriptionRequestDetailView(GenericDetailViewMixin):
    model = PrescriptionRequest
    template_name = 'telepharmacy/pharmacyprescriptionrequest_detail.html'
    owner_lookup = 'pharmacy__user'
    pharmacist_lookup = 'pharmacy__user__organization__members__user'



class EncounterPrescriptionRequestCreateView(ListView):
    model = Pharmacy
    template_name = "telepharmacy/pharmacy_list.html"
    paginate_by = 20

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        organization = PharmacyFilter(self.request.GET, queryset=self.model.objects.filter(is_completed=True))
        context['filter_form'] = organization.form
        paginator = Paginator(organization.qs, 20)
        page_number = self.request.GET.get('page')
        user_page_object = paginator.get_page(page_number)
        context['object_list'] = user_page_object
        context['encounter_id'] = self.kwargs.get('encounter_id')
        return context

    def post(self, request, *args, **kwargs):
        """Handle pharmacy selection to create PrescriptionRequest."""
        encounter_id = kwargs.get("encounter_id")
        pharmacy_id = request.POST.get("pharmacy_id")

        encounter = get_object_or_404(Encounter, id=encounter_id)
        pharmacy = get_object_or_404(Pharmacy, id=pharmacy_id)

        # Create PrescriptionRequest
        prescription_request = PrescriptionRequest.objects.create(
            encounter=encounter,
            pharmacy=pharmacy,
            priority="routine"
        )

        messages.success(request, f"Prescription Request created for {pharmacy.name}")
        return redirect("telepharmacy:prescriptionrequest_list")


class PrescriptionRequestListView(GenericListViewMixin):
    model = PrescriptionRequest
    filter_class = PrescriptionRequestFilter
    form_class = get_dynamic_crispy_form(model, fields=['encounter', 'pharmacy', 'priority'])
    owner_lookup = 'encounter__appointment__doctor__organization__owned_by'
    doctor_lookup = 'encounter__appointment__doctor__user'
    patient_lookup = 'encounter__patient'


class PrescriptionRequestDetailView(GenericDetailViewMixin):
    model = PrescriptionRequest
    owner_lookup = 'encounter__appointment__doctor__organization__owned_by'
    doctor_lookup = 'encounter__appointment__doctor__user'
    patient_lookup = 'encounter__patient'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['available_prescriptions'] = self.get_available_prescriptions()
        return context

    def get_available_prescriptions(self):
        """Get prescriptions from the encounter that aren't already in the request"""
        if self.object.encounter:
            encounter_prescriptions = Prescription.objects.filter(
                encounter=self.object.encounter
            )
            existing_prescription_ids = self.object.items.values_list('prescription_id', flat=True)
            return encounter_prescriptions.exclude(id__in=existing_prescription_ids)
        return Prescription.objects.none()


class ProcessPrescriptionRequestView(LoginRequiredMixin, UpdateView):
    """View for pharmacist to process a prescription request"""
    model = PrescriptionRequest
    fields = []  # No form fields, handled via actions
    template_name = 'telepharmacy/prescriptionrequest_process.html'

    def form_valid(self, form):
        prescription_request = form.instance

        # # Verify signature if not already verified
        # if not prescription_request.signature_verified:
        #     # This would call your signature verification logic
        #     if not self.verify_prescription_signature(prescription_request):
        #         form.add_error(None, 'Digital signature verification failed')
        #         return self.form_invalid(form)

        # Update request status and reviewer
        prescription_request.status = 'processing'
        prescription_request.reviewed_by = self.request.user.pharmacist_profile
        prescription_request.reviewed_at = timezone.now()
        prescription_request.save()

        messages.success(self.request, 'Prescription request is now being processed.')
        return redirect('telepharmacy:pharmacyprescriptionrequest_detail', pk=prescription_request.pk)

    def verify_prescription_signature(self, prescription_request):
        """Verify digital signature of prescriptions"""
        # Implement your signature verification logic here
        # This would check each prescription's digital signature
        try:
            for item in prescription_request.items.all():
                if not item.prescription.verify_signature():
                    return False
            return True
        except Exception as e:
            return False


class CreateOrderFromRequestView(LoginRequiredMixin, View):
    """View to create order from prescription request"""

    def get(self, request, pk):
        prescription_request = get_object_or_404(PrescriptionRequest, pk=pk)

        # Check permissions - must be from same pharmacy
        if not request.user.pharmacist_profile.pharmacy == prescription_request.pharmacy:
            messages.error(request, 'You do not have permission to create orders for this pharmacy.')
            return redirect('telepharmacy:pharmacyprescriptionrequest-detail', pk=pk)

        try:
            order = create_prescription_order_from_request(
                prescription_request=prescription_request,
                order_type='delivery'
            )
            messages.success(request, f'Order {order.order_number} created successfully!')
            return redirect('telepharmacy:prescriptionorder_detail', pk=order.pk)

        except ValidationError as e:
            messages.error(request, f'Error creating order: {str(e)}')
            return redirect('telepharmacy:pharmacyprescriptionrequest_detail', pk=pk)

        except Exception as e:
            messages.error(request, f'Unexpected error: {str(e)}')
            return redirect('telepharmacy:pharmacyprescriptionrequest_detail', pk=pk)


class RejectPrescriptionRequestView(LoginRequiredMixin, UpdateView):
    """View to reject a prescription request"""
    model = PrescriptionRequest
    fields = ['review_notes']
    template_name = 'telepharmacy/prescriptionrequest_reject.html'

    def form_valid(self, form):
        # Get the prescription request instance
        prescription_request = form.instance

        # Validate that the request can be rejected
        if prescription_request.status not in ['pending', 'processing']:
            messages.error(self.request, 'Only pending or processing requests can be rejected.')
            return redirect('telepharmacy:pharmacyprescriptionrequest_detail', pk=prescription_request.pk)

        # Get the rejection reason from form data
        rejection_reason = form.cleaned_data.get('review_notes', '').strip()

        if not rejection_reason:
            messages.error(self.request, 'Please provide a reason for rejection.')
            return self.form_invalid(form)

        # Update the prescription request
        prescription_request.status = 'rejected'
        prescription_request.reviewed_by = self.request.user.pharmacist_profile
        prescription_request.reviewed_at = timezone.now()
        prescription_request.save()
        messages.success(self.request, 'Prescription request has been rejected.')
        return redirect('telepharmacy:pharmacyprescriptionrequest_detail', pk=prescription_request.pk)


class PrescriptionRequestCreateView(AjaxCRUDView):
    model = PrescriptionRequest
    form_class = get_dynamic_crispy_form(model, fields=['encounter', 'pharmacy', 'priority'])


class PrescriptionRequestUpdateView(AjaxCRUDView):
    model = PrescriptionRequest
    form_class = get_dynamic_crispy_form(model, fields=['encounter', 'pharmacy', 'priority'])


class PrescriptionRequestSubmitView(LoginRequiredMixin, View):
    model = PrescriptionRequest

    def get(self, request, *args, **kwargs):
        obj = get_object_or_404(self.model, id=self.kwargs.get('pk'))
        if not obj.items.exists():
            messages.error(request,
                           'Cannot submit prescription request without any items. Please add at least one prescription item.')
            return redirect('telepharmacy:prescriptionrequest_detail', pk=obj.id)
        obj.status = 'pending'
        obj.save()
        messages.success(request, 'Prescription has Been successfully Submitted.')
        return redirect('telepharmacy:prescriptionrequest_detail', pk=obj.id)


class PrescriptionRequestDeleteView(LoginRequiredMixin, View):
    model = PrescriptionRequest

    def get(self, request, *args, **kwargs):
        obj = get_object_or_404(self.model, id=self.kwargs.get('pk'))
        obj.delete()
        messages.success(request, 'Prescription Request Been successfully Deleted.')
        return redirect('telepharmacy:prescriptionrequest_list')


class PrescriptionRequestItemDeleteView(GenericDeleteViewMixin):
    model = PrescriptionRequestItem

    def get(self, request, *args, **kwargs):
        obj = get_object_or_404(self.model, id=self.kwargs.get('pk'))
        prescription_request_id = obj.request.pk
        obj.delete()
        messages.success(request, 'Prescription item removed successfully.')
        return redirect('telepharmacy:prescriptionrequest_detail', pk=prescription_request_id)


class PrescriptionOrderListView(GenericListViewMixin):
    model = PrescriptionOrder
    filter_class = PrescriptionOrderFilter
    owner_lookup = 'pharmacy__user'
    pharmacist_lookup = 'pharmacy__user__organization__members__user'
    patient_lookup = 'prescription_request__encounter__patient'


class PrescriptionOrderDetailView(LoginRequiredMixin, DetailView):
    model = PrescriptionOrder
    template_name = 'telepharmacy/prescriptionorder_detail.html'
    context_object_name = 'order'

    def get_object(self, queryset=None):
        return get_object_or_404(
            PrescriptionOrder.objects.select_related(
                'pharmacy',
                'prescription_request',
                'prescription_request__encounter',
                'verified_by'
            ).prefetch_related(
                'items__prescription_item',
                'items__drug',
                'items__verified_by',
                'transactions',
                'refill_requests',
                'consultations__pharmacist'
            ),
            pk=self.kwargs.get('pk')
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        order = self.get_object()

        # Get available pharmacists for this pharmacy
        pharmacists = Pharmacist.objects.filter(
            pharmacy=order.pharmacy,
            is_active=True
        ).select_related('user')

        context['subtitle'] = 'Order Details'
        context['content_head_title'] = 'Order Detail'
        context['pharmacists'] = pharmacists
        context['consultation_form'] = ConsultationCreateForm(
            initial={'order': order.id}
        )
        context['consultation_types'] = PharmacistConsultation.CONSULTATION_TYPES

        return context


class PharmacistAvailabilityView(LoginRequiredMixin, TemplateView):
    template_name = "telepharmacy/pharmacist_availability.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        order = get_object_or_404(PrescriptionOrder, pk=self.kwargs["order_id"])
        pharmacist = get_object_or_404(Pharmacist, pk=self.kwargs["pharmacist_id"], pharmacy=order.pharmacy)

        tz = ZoneInfo(order.pharmacy.timezone or "UTC")
        today_local = timezone.now().astimezone(tz).date()
        slots_today = compute_available_slots(pharmacist=pharmacist, pharmacy=order.pharmacy, target_date=today_local)

        ctx.update({
            "order": order,
            "pharmacist": pharmacist,
            "today": today_local,
            "slots_today": slots_today,
            "consultation_form": ConsultationCreateForm(initial={"order": order.id}),
        })
        return ctx


@api_view(['GET'])
def get_available_slots(request, pharmacist_id, order_id):
    """
    API endpoint to get available time slots for a pharmacist
    considering breaks, holidays, buffer time, and existing appointments
    """
    try:
        # 1. Get selected date
        date_str = request.GET.get('date')
        if not date_str:
            return Response({'error': 'Date parameter is required'}, status=400)
        selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()

        # 2. Get pharmacist and order
        pharmacist = Pharmacist.objects.get(id=pharmacist_id)
        order = PrescriptionOrder.objects.get(id=order_id)

        # 3. Check for holiday
        holidays = PharmacistHoliday.objects.filter(
            pharmacist=pharmacist,
            start_date__lte=selected_date,
            end_date__gte=selected_date,
        )
        if holidays.exists():
            return Response({'slots': [], 'message': 'Pharmacist is on holiday on this day'})

        # 4. Get pharmacist regular availability for the day
        day_of_week = selected_date.weekday()
        availabilities = pharmacist.availabilities.filter(
            day_of_week=day_of_week,
            is_available=True
        )
        if not availabilities.exists():
            return Response({'slots': [], 'message': 'Pharmacist not available on this day'})

        # 5. Prepare datetime range for the day
        start_datetime = timezone.make_aware(datetime.combine(selected_date, datetime.min.time()))
        end_datetime = start_datetime + timedelta(days=1)

        # 6. Get booked consultations
        booked_slots = PharmacistConsultation.objects.filter(
            pharmacist=pharmacist,
            consultation_date__gte=start_datetime,
            consultation_date__lt=end_datetime,
            status__in=['scheduled', 'in-progress']
        )

        # 7. Get blocked time slots
        blocked_slots = PharmacistTimeSlot.objects.filter(
            pharmacist=pharmacist,
            start_datetime__gte=start_datetime,
            end_datetime__lt=end_datetime,
            status='blocked',
            is_active=True
        )

        # 8. Get breaks for this day
        breaks = []
        for brk in pharmacist.breaks.all():
            slot_start = timezone.make_aware(datetime.combine(selected_date, brk.start_time))
            slot_end = timezone.make_aware(datetime.combine(selected_date, brk.end_time))
            breaks.append({'start': slot_start, 'end': slot_end})

        # 9. Generate available slots
        available_slots = []
        appointment_duration = timedelta(minutes=pharmacist.appointment_duration)
        buffer_time = timedelta(minutes=pharmacist.buffer_time)

        for availability in availabilities:
            current_time = datetime.combine(selected_date, availability.start_time)
            end_time = datetime.combine(selected_date, availability.end_time)

            while current_time + appointment_duration <= end_time:
                slot_start = timezone.make_aware(current_time)
                slot_end = slot_start + appointment_duration

                # Assume slot is available
                is_available = True

                # Check against booked consultations
                for booked in booked_slots:
                    booked_end = booked.consultation_date + timedelta(
                        minutes=booked.duration_minutes or pharmacist.appointment_duration
                    )
                    if (slot_start < booked_end) and (slot_end > booked.consultation_date):
                        is_available = False
                        break

                # Check against blocked slots
                if is_available:
                    for blocked in blocked_slots:
                        if (slot_start < blocked.end_datetime) and (slot_end > blocked.start_datetime):
                            is_available = False
                            break

                # Check against breaks
                if is_available:
                    for brk in breaks:
                        if (slot_start < brk['end']) and (slot_end > brk['start']):
                            is_available = False
                            break

                if is_available:
                    available_slots.append({
                        'start': slot_start.isoformat(),
                        'end': slot_end.isoformat(),
                        'display': slot_start.strftime('%I:%M %p')
                    })

                # Move to next slot with buffer
                current_time += appointment_duration + buffer_time

        return Response({'slots': available_slots})

    except (Pharmacist.DoesNotExist, PrescriptionOrder.DoesNotExist) as e:
        return Response({'error': str(e)}, status=404)
    except Exception as e:
        return Response({'error': str(e)}, status=500)


stripe.api_key = settings.STRIPE_SECRET_TEST_KEY


@method_decorator(csrf_exempt, name='dispatch')
class CreatePaymentView(View):
    """
    Creates a consultation and redirects user to Stripe checkout for a selected slot.
    """

    def post(self, request, *args, **kwargs):
        try:
            order_id = self.kwargs.get('order_id')
            pharmacist_id = self.kwargs.get('pharmacist_id')

            order = get_object_or_404(PrescriptionOrder, id=order_id)
            pharmacist = get_object_or_404(Pharmacist, id=pharmacist_id)

            slot_start_iso = request.POST.get('consultation_date')
            consultation_type = request.POST.get('consultation_type', 'general')
            notes = request.POST.get('notes', '')

            # Validate and parse the consultation date
            if not slot_start_iso:
                return JsonResponse({'error': 'Consultation date is required'}, status=400)

            try:
                # Parse the datetime string
                consultation_date = parse_datetime(slot_start_iso)
                if consultation_date is None:
                    # Try different parsing approaches
                    try:
                        # Handle ISO format with timezone
                        import datetime
                        if 'Z' in slot_start_iso:
                            consultation_date = datetime.datetime.fromisoformat(slot_start_iso.replace('Z', '+00:00'))
                        else:
                            consultation_date = datetime.datetime.fromisoformat(slot_start_iso)
                    except (ValueError, TypeError):
                        # Try parsing as timestamp
                        try:
                            consultation_date = datetime.datetime.fromtimestamp(float(slot_start_iso))
                        except (ValueError, TypeError):
                            return JsonResponse({'error': 'Invalid date format'}, status=400)

            except (ValueError, TypeError) as e:
                return JsonResponse({'error': f'Invalid date format: {str(e)}'}, status=400)

            # Create consultation first (without payment status)
            try:
                consultation = PharmacistConsultation.objects.create(
                    order=order,
                    pharmacist=pharmacist,
                    consultation_date=consultation_date,
                    title=f"Consultation with {pharmacist.user.get_full_name()}",
                    duration_minutes=pharmacist.appointment_duration,
                    patient=request.user,
                    consultation_type=consultation_type,
                    notes=notes,
                    payment_amount=pharmacist.appointment_fee,
                    status='pending_payment',
                    platform_type='zoom',
                )

            except IntegrityError as e:
                return JsonResponse({'error': f'Database error: {str(e)}'}, status=400)
            except Exception as e:
                return JsonResponse({'error': f'Error creating consultation: {str(e)}'}, status=500)
            amount = int(pharmacist.appointment_fee * 100)
            try:
                checkout_session = stripe.checkout.Session.create(
                    payment_method_types=['card'],
                    line_items=[{
                        'price_data': {
                            'currency': 'usd',
                            'product_data': {
                                'name': f'Consultation with {pharmacist.user.get_full_name()}',
                            },
                            'unit_amount': amount,
                        },
                        'quantity': 1,
                    }],
                    mode='payment',
                    success_url=(
                            request.build_absolute_uri(reverse('telepharmacy:payment_success'))
                            + f"?consultation_id={consultation.id}&session_id={{CHECKOUT_SESSION_ID}}"
                    ),
                    cancel_url=request.build_absolute_uri(
                        reverse('telepharmacy:payment_cancel')
                        + f'?consultation_id={consultation.id}'
                    ),
                    metadata={
                        'consultation_id': consultation.id,
                        'order_id': order.id,
                        'pharmacist_id': pharmacist.id
                    }
                )

            except Exception as e:
                consultation.delete()
                return JsonResponse({'error': f'Payment processing error: {str(e)}'}, status=500)

            return JsonResponse({'redirect_url': checkout_session.url})

        except Exception as e:
            return JsonResponse({'error': 'An unexpected error occurred. Please try again.'}, status=500)


class PaymentSuccessView(View):
    """
    Handle successful payment and update consultation status
    """

    def get(self, request, *args, **kwargs):
        consultation_id = request.GET.get('consultation_id')
        consultation = get_object_or_404(PharmacistConsultation, id=consultation_id)
        # 1️⃣ Find or create invoice for this order
        invoice, created = Invoice.objects.get_or_create(
            organization=consultation.pharmacist.pharmacy.user.organization,
            pharmacist_consultation_id=str(consultation.id),  # we’re storing order reference
            patient=consultation.order.prescription_request.encounter.patient,
            defaults={
                "due_date": timezone.now().date(),
                "status": "paid",
                "total_amount": consultation.pharmacist.appointment_fee,
                "subtotal": consultation.pharmacist.appointment_fee,
                "tax": 0,
                "discount": 0,
                "service_type": "3",  # Medicine Purchase
            },
        )
        if created:
            invoice.generate_invoice_number()
            invoice.save()

        # 2️⃣ Create payment record
        Payment.objects.create(
            invoice=invoice,
            amount=consultation.pharmacist.appointment_fee,
            payment_method="online",
            payment_source="3",  # Medicine Purchase
            transaction_id=request.GET.get("session_id", ""),  # optional from Stripe
            notes=f"Payment for Pharmacist Consultation of  {consultation.pharmacist.appointment_fee}",
        )

        # 3️⃣ Update invoice + order statuses
        invoice.status = "paid"
        invoice.save(update_fields=["status"])

        consultation.payment_amount = invoice.total_amount
        consultation.save()

        # 4️⃣ Show message
        messages.success(
            request,
            f"Payment successful for Prescription Order {invoice.invoice_number}. "
            f"Invoice #{invoice.invoice_number} has been marked as paid."
        )

        consultation.status = 'scheduled'
        consultation.save()
        # 4️⃣ Settlement logic (fees + vendor credit + charges)
        calculate_order_amounts_and_charges_on_completion(invoice)
        try:
            config = ZoomConfig.objects.filter(user=consultation.pharmacist.pharmacy.user, is_active=True).first()
            if not config:
                raise Exception("Zoom Configuration is not setup Yet")
            token = get_valid_zoom_token(config)
            create_zoom_meeting(consultation.title, consultation.consultation_date, consultation.duration_minutes,
                                token, consultation.host_video, consultation.client_video)
        except Exception as e:
            pass
        return redirect('telepharmacy:prescriptionorder_detail', pk=consultation.order.id)


class PaymentCancelView(View):
    """
    Handle cancelled payment
    """

    def get(self, request, *args, **kwargs):
        consultation_id = request.GET.get('consultation_id')
        consultation = get_object_or_404(PharmacistConsultation, id=consultation_id)
        consultation.delete()
        messages.info(request, 'Payment was cancelled. Please try again if you still want to schedule a consultation.')
        return redirect('telepharmacy:prescriptionorder_detail', pk=consultation.order.id)


class ConsultationCreateView(LoginRequiredMixin, CreateView):
    model = PharmacistConsultation
    form_class = ConsultationCreateForm
    template_name = 'telepharmacy/consultation_create.html'

    def get_success_url(self):
        return reverse_lazy('order-detail', kwargs={'pk': self.object.order.id})

    def form_valid(self, form):
        # Set the pharmacist based on the selected user
        pharmacist_user_id = form.cleaned_data['pharmacist_user']
        pharmacist = get_object_or_404(Pharmacist, user_id=pharmacist_user_id)

        form.instance.pharmacist = pharmacist.user
        form.instance.order = get_object_or_404(PrescriptionOrder, id=form.cleaned_data['order'])
        form.instance.patient = form.instance.order.prescription_request.encounter.patient.user

        response = super().form_valid(form)
        messages.success(self.request, 'Consultation scheduled successfully!')
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        order_id = self.kwargs.get('order_id')
        context['order'] = get_object_or_404(PrescriptionOrder, id=order_id)
        return context


class PrescriptionShipmentUpdateView(GenericUpdateViewMixin):
    model = PrescriptionShipment
    form_class = get_dynamic_crispy_form(
        model,
        fields=['shipping_method', 'provider', 'tracking_id', 'tracking_url', 'tracking_number', 'description',
                'shipment_status', 'estimated_delivery', 'reached_at']
    )

    def get_object(self, queryset=None):
        return get_object_or_404(PrescriptionShipment, id=self.kwargs.get('pk'))

    def get_success_url(self):
        messages.success(self.request, "Shipment Successfully updated")
        return reverse('telepharmacy:prescriptionorder_detail', kwargs={'pk': self.object.order.id})


class PrescriptionRefillRequestListView(GenericListViewMixin):
    model = PrescriptionRefillRequest
    filter_class = PrescriptionRefillRequestFilter


class BillingTransactionListView(GenericListViewMixin):
    model = BillingTransaction
    filter_class = BillingTransactionFilter
    owner_lookup = 'order__pharmacy__user'
    pharmacist_lookup = 'order__pharmacy__user__organization__members__user'
    patient_lookup = 'order__prescription_request__encounter__patient'


class PrescriptionShipmentListView(GenericListViewMixin):
    model = PrescriptionShipment
    filter_class = PrescriptionShipmentFilter
    form_class = get_dynamic_crispy_form(model, exclude=['order'])
    owner_lookup = 'order__pharmacy__user'
    pharmacist_lookup = 'order__pharmacy__user__organization__members__user'
    patient_lookup = 'order__prescription_request__encounter__patient'


class PrescriptionAjaxShipmentUpdateView(AjaxCRUDView):
    model = PrescriptionShipment
    form_class = get_dynamic_crispy_form(model, exclude=['order'])


class PrescriptionOrderCreatePaymentView(LoginRequiredMixin, View):
    """
    Creates a Stripe Checkout session for a PrescriptionOrder
    """

    def post(self, request, *args, **kwargs):
        try:
            order_id = self.kwargs.get("pk")
            order = get_object_or_404(PrescriptionOrder, id=order_id)

            amount = int(order.total_amount * 100)  # Stripe uses cents

            checkout_session = stripe.checkout.Session.create(
                payment_method_types=["card"],
                line_items=[
                    {
                        "price_data": {
                            "currency": "usd",
                            "product_data": {
                                "name": f"Prescription Order {order.order_number}",
                            },
                            "unit_amount": amount,
                        },
                        "quantity": 1,
                    }
                ],
                mode="payment",
                success_url=(
                        request.build_absolute_uri(reverse("telepharmacy:prescriptionorderpayment_success"))
                        + f"?order_id={order.id}&session_id={{CHECKOUT_SESSION_ID}}"
                ),
                cancel_url=request.build_absolute_uri(
                    reverse("telepharmacy:prescriptionorderpayment_cancel") + f"?order_id={order.id}"
                ),
                metadata={
                    "order_id": order.id,
                    "order_number": order.order_number,
                    "pharmacy_id": order.pharmacy.id,
                },
            )

            # ✅ redirect user to Stripe checkout page
            return redirect(checkout_session.url)

        except Exception as e:
            return HttpResponseServerError("Payment processing error: " + str(e))


class PrescriptionOrderPaymentSuccessView(LoginRequiredMixin, View):
    """
    Handle successful payment and update order + billing records
    """

    def get(self, request, *args, **kwargs):
        order_id = request.GET.get("order_id")
        order = get_object_or_404(PrescriptionOrder, id=order_id)

        # 1️⃣ Find or create invoice for this order
        invoice, created = Invoice.objects.get_or_create(
            organization=order.pharmacy.user.organization,
            prescription_order_id=str(order.id),  # we’re storing order reference
            patient=order.prescription_request.encounter.patient,
            defaults={
                "due_date": timezone.now().date(),
                "status": "unpaid",
                "total_amount": order.total_amount,
                "subtotal": order.subtotal,
                "tax": order.tax_amount,
                "discount": order.discount_amount,
                "service_type": "2",  # Medicine Purchase
            },
        )
        if created:
            invoice.generate_invoice_number()
            invoice.save()

        # 2️⃣ Create payment record
        Payment.objects.create(
            invoice=invoice,
            amount=order.total_amount,
            payment_method="online",  # because this came from Stripe
            payment_source="2",  # Medicine Purchase
            transaction_id=request.GET.get("session_id", ""),  # optional from Stripe
            notes=f"Payment for Prescription Order {order.order_number}",
        )

        # 3️⃣ Update invoice + order statuses
        invoice.status = "paid"
        invoice.save(update_fields=["status"])

        order.payment_status = "paid"
        order.save(update_fields=["payment_status"])
        # 4️⃣ Settlement logic
        calculate_order_amounts_and_charges_on_completion(invoice)
        # 4️⃣ Show message
        messages.success(
            request,
            f"Payment successful for Prescription Order {order.order_number}. "
            f"Invoice #{invoice.invoice_number} has been marked as paid."
        )
        return redirect("telepharmacy:prescriptionorder_detail", pk=order.id)


class PrescriptionOrderPaymentCancelView(LoginRequiredMixin, View):
    """
    Handle cancelled payment
    """

    def get(self, request, *args, **kwargs):
        order_id = request.GET.get("order_id")
        order = get_object_or_404(PrescriptionOrder, id=order_id)

        # Update payment status
        order.payment_status = "failed"
        order.save(update_fields=["payment_status"])

        messages.warning(
            request,
            f"Payment was cancelled for Prescription Order {order.order_number}.",
        )
        return redirect("telepharmacy:prescriptionorder_detail", pk=order.id)
