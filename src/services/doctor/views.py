import random
import string
from django.contrib import messages
from django.core.mail import send_mail
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views import View
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.utils import timezone

import stripe

from core import settings
from src.services.billing.models import Invoice, Payment
from src.services.appointment.models import Appointment, AppointmentTransaction
from src.services.consultations.bll import create_zoom_meeting, get_valid_zoom_token
from src.services.consultations.models import AppointmentConsultation, ZoomConfig
from src.services.finance.bll import calculate_order_amounts_and_charges_on_completion
from .filters import DoctorFilter
from .forms import UserForm, DoctorForm, DoctorAvailabilityForm, DoctorBreakForm, DoctorHolidayForm, \
    DoctorExperienceForm, DoctorSpecialityForm, DoctorServicesForm, DoctorAwardForm, DoctorClinicForm, ClinicTimingForm
from .mixins import GenericListViewMixin, GenericDetailViewMixin, GenericCreateViewMixin, GenericDeleteViewMixin
from .models import Doctor, DoctorAvailability, DoctorBreak, DoctorHoliday, DoctorExperience, DoctorSpeciality, \
    DoctorServices, DoctorAward, DoctorClinic, ClinicTiming
from ..organization.models import OrganizationMember
from ...core.mixins import AjaxCRUDView, CustomPermissionMixin
from .mixins import BookingContextMixin, BookingFormMixin


class DoctorListView(GenericListViewMixin):
    model = Doctor
    form_class = DoctorForm
    filter_class = DoctorFilter
    owner_lookup = 'organization__owned_by'


class DoctorCreateView(View):
    template_name = 'doctor/doctor_form.html'
    success_url = 'doctor:doctor_list'

    def get(self, request, *args, **kwargs):
        user_form = UserForm()
        doctor_form = DoctorForm()
        return render(request, self.template_name, {
            'user_form': user_form,
            'doctor_form': doctor_form,
        })

    def generate_random_password(self, length=12):
        """Generate a random password with letters, digits, and special characters"""
        characters = string.ascii_letters + string.digits + string.punctuation
        return ''.join(random.choice(characters) for i in range(length))

    def send_credentials_email(self, user, password):
        """Send email with login credentials to the new user"""
        subject = 'Your Pharmacist Account Credentials'
        message = f"""
        Hello {user.first_name} {user.last_name},

        Your Doctor account has been created successfully.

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

    def post(self, request, *args, **kwargs):
        user_form = UserForm(request.POST, request.FILES)
        doctor_form = DoctorForm(request.POST)
        if user_form.is_valid() and doctor_form.is_valid():
            user = user_form.save(commit=False)
            password = self.generate_random_password()
            user.set_password(password)
            user.role = "doctor"
            user.is_organizational = True
            user.save()
            organization = self.request.user.get_organization()
            # Create organization member entry
            OrganizationMember.objects.get_or_create(
                organization=organization,
                user=user,
                role="doctor"
            )
            doctor = doctor_form.save(commit=False)
            doctor.organization = request.user.get_organization()
            doctor.user = user
            doctor.save()
            self.send_credentials_email(user, password)
            return redirect(self.success_url)

        return render(request, self.template_name, {
            'user_form': user_form,
            'doctor_form': doctor_form,
        })


class DoctorUpdateView(AjaxCRUDView):
    model = Doctor


class DoctorDetailView(GenericDetailViewMixin):
    model = Doctor
    owner_lookup = 'organization__owned_by'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        doctor = self.object

        context.update({
            # Availability
            'availability_form_model': DoctorAvailability,
            'availability_form': DoctorAvailabilityForm(),
            'availability_form_url': reverse('doctor:doctoravailability_create', kwargs={'doctor_pk': doctor.pk}),

            # Breaks
            'break_form_model': DoctorBreak,
            'break_form': DoctorBreakForm(),
            'break_form_url': reverse('doctor:doctorbreak_create', kwargs={'doctor_pk': doctor.pk}),

            # Holidays
            'holiday_form_model': DoctorHoliday,
            'holiday_form': DoctorHolidayForm(),
            'holiday_form_url': reverse('doctor:doctorholiday_create', kwargs={'doctor_pk': doctor.pk}),

            # Experience
            'experience_form_model': DoctorExperience,
            'experience_form': DoctorExperienceForm(),
            'experience_form_url': reverse('doctor:doctorexperience_create', kwargs={'doctor_pk': doctor.pk}),

            # Specialities
            'speciality_form_model': DoctorSpeciality,
            'speciality_form': DoctorSpecialityForm(),
            'speciality_form_url': reverse('doctor:doctorspeciality_create', kwargs={'doctor_pk': doctor.pk}),

            # Services
            'services_form_model': DoctorServices,
            'services_form': DoctorServicesForm(),
            'services_form_url': reverse('doctor:doctorservice_create', kwargs={'doctor_pk': doctor.pk}),

            # Awards
            'award_form_model': DoctorAward,
            'award_form': DoctorAwardForm(),
            'award_form_url': reverse('doctor:doctoraward_create', kwargs={'doctor_pk': doctor.pk}),

            # Clinic
            'clinic_form_model': DoctorClinic,
            'clinic_form': DoctorClinicForm(),
            'clinic_form_url': reverse('doctor:doctorclinic_create', kwargs={'doctor_pk': doctor.pk}),
        })

        return context


class DoctorBookingPortalView(LoginRequiredMixin, BookingContextMixin, BookingFormMixin, TemplateView):
    template_name = 'doctor/doctor_booking.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        doctor_id = self.kwargs.get('doctor_id') or self.kwargs.get('pk')
        if doctor_id:
            booking_ctx = self.get_booking_context(doctor_id)
            context.update(booking_ctx)
            context['doctor_id'] = doctor_id
            context['booking_types'] = ['Clinic', 'Online']
        else:
            context['error'] = 'Doctor not specified'
        return context

    def post(self, request, *args, **kwargs):
        doctor_id = self.kwargs.get('doctor_id') or self.kwargs.get('pk')
        return self.handle_booking_submission(request, doctor_id)


class BookingPaymentSuccessView(LoginRequiredMixin, View):
    """Handles success page for doctor booking payments."""

    template_name = "website/booking_success.html"

    def get(self, request, *args, **kwargs):
        session_id = request.GET.get("session_id")
        if not session_id:
            print("❌ No session_id provided, redirecting to home")
            return redirect("website:home")

        print(f"✅ Stripe session_id received: {session_id}")

        appointment = None
        session = None

        # ------------------------
        # 1️⃣ Fetch Stripe Session
        # ------------------------
        try:
            session = stripe.checkout.Session.retrieve(session_id)
            metadata = session.metadata or {}
            print(f"✅ Stripe session retrieved: {session.id}, metadata: {metadata}")
        except Exception as e:
            print(f"❌ Stripe session fetch error: {e}")
            messages.error(request, f"Stripe session error: {str(e)}")
            return redirect("website:home")

        appointment_id = metadata.get("appointment_id")
        transaction_db_id = metadata.get("transaction_db_id")
        consultation_id = metadata.get("consultation_id")

        # ------------------------
        # 2️⃣ Update Appointment & Transaction
        # ------------------------
        if appointment_id:
            appointment = Appointment.objects.select_related("doctor__user").filter(id=appointment_id).first()
        if session.payment_status == "paid" and appointment:
            txn = None
            if transaction_db_id:
                txn = AppointmentTransaction.objects.filter(id=transaction_db_id).first()
                print(f"Transaction found: {txn.id if txn else 'None'}")

            if txn and txn.status != "completed":
                notes = (txn.notes or "")
                if session.payment_intent and f"payment_intent={session.payment_intent}" not in notes:
                    notes = f"{notes} | payment_intent={session.payment_intent}".strip()

                txn.status = "completed"
                txn.notes = notes
                txn.payment_method = "card"
                txn.save(update_fields=["status", "notes", "payment_method"])

            if appointment.status != "accepted":
                appointment.status = "accepted"
                appointment.save(update_fields=["status"])

        # ------------------------
        # 3️⃣ Create Invoice + Payment
        # ------------------------
        if consultation_id:
            consultation = get_object_or_404(AppointmentConsultation, id=consultation_id)

            invoice, created = Invoice.objects.get_or_create(
                organization=appointment.doctor.organization,
                doctor_consultation_id=str(consultation.id),
                patient=consultation.patient,
                defaults={
                    "due_date": timezone.now().date(),
                    "status": "paid",
                    "total_amount": consultation.payment_amount,
                    "subtotal": consultation.payment_amount,
                    "tax": 0,
                    "discount": 0,
                    "service_type": "1",
                },
            )
            if created:
                invoice.generate_invoice_number()
                invoice.save()
                print(f"✅ New Invoice {invoice.id} created")
            else:
                print(f"ℹ️ Existing Invoice {invoice.id} found")

            Payment.objects.create(
                invoice=invoice,
                amount=consultation.payment_amount,
                payment_method="online",
                payment_source="3",  # Medicine Purchase
                transaction_id=session_id,
                notes=f"Payment for Pharmacist Consultation of {consultation.payment_amount}",
            )

            invoice.status = "paid"
            invoice.save(update_fields=["status"])

            consultation.payment_amount = invoice.total_amount
            consultation.save()

            # ✅ Settlement logic
            calculate_order_amounts_and_charges_on_completion(invoice)

            # ------------------------
            # 4️⃣ Try Zoom meeting setup
            # ------------------------
            try:
                config = ZoomConfig.objects.filter(
                    user=consultation.doctor.organization.owned_by,
                    is_active=True,
                ).first()
                if config:
                    token = get_valid_zoom_token(config)
                    create_zoom_meeting(
                        consultation.title,
                        consultation.consultation_date,
                        consultation.duration_minutes,
                        token,
                        consultation.host_video,
                        consultation.client_video,
                    )
                    print(f"✅ Zoom meeting created for consultation {consultation.id}")
                else:
                    print("❌ No active Zoom config found")
            except Exception as e:
                print(f"❌ Zoom setup failed: {e}")
                messages.warning(request, f"Zoom setup failed: {str(e)}")

        context = {
            "appointment": appointment,
            "session_id": session_id,
        }
        return render(request, self.template_name, context)


class BaseDoctorCreateView(AjaxCRUDView):

    def post_additional_data(self, instance):
        doctor = get_object_or_404(Doctor, id=self.kwargs.get('doctor_pk'))
        instance.doctor = doctor


class DoctorAvailabilityCreateView(BaseDoctorCreateView):
    model = DoctorAvailability
    form_class = DoctorAvailabilityForm


class DoctorAvailabilityDeleteView(CustomPermissionMixin, View):
    permission_action = 'delete'

    def get(self, request, *args, **kwargs):
        obj = get_object_or_404(DoctorAvailability, pk=kwargs['pk'])
        doctor = obj.doctor
        obj.delete()
        messages.success(self.request, "Doctor Availability Removed")
        return redirect(reverse('doctor:doctor_detail', kwargs={'pk': doctor.id}))


class DoctorBreakCreateView(BaseDoctorCreateView):
    model = DoctorBreak
    form_class = DoctorBreakForm


class DoctorHolidayCreateView(BaseDoctorCreateView):
    model = DoctorHoliday
    form_class = DoctorHolidayForm


class DoctorExperienceCreateView(BaseDoctorCreateView):
    model = DoctorExperience
    form_class = DoctorExperienceForm


class DoctorSpecialityCreateView(BaseDoctorCreateView):
    model = DoctorSpeciality
    form_class = DoctorSpecialityForm


class DoctorServicesCreateView(BaseDoctorCreateView):
    model = DoctorServices
    form_class = DoctorServicesForm


class DoctorAwardCreateView(BaseDoctorCreateView):
    model = DoctorAward
    form_class = DoctorAwardForm


class DoctorAwardDeleteView(CustomPermissionMixin, View):
    permission_action = 'delete'

    def get(self, request, *args, **kwargs):
        obj = get_object_or_404(DoctorAward, pk=kwargs['pk'])
        doctor = obj.doctor
        obj.delete()
        messages.success(self.request, "Doctor Award Removed")
        return redirect(reverse('doctor:doctor_detail', kwargs={'pk': doctor.id}))


class DoctorClinicCreateView(BaseDoctorCreateView):
    model = DoctorClinic
    form_class = DoctorClinicForm


class ClinicTimingCreateView(AjaxCRUDView):
    model = ClinicTiming
    form_class = ClinicTimingForm

    def post_additional_data(self, instance):
        clinic = get_object_or_404(DoctorClinic, id=self.kwargs.get('clinic_id'))
        instance.clinic = clinic
