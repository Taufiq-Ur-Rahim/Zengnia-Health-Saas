from django.contrib import messages
from django.core.mail import send_mail
from django.http import JsonResponse
from django.shortcuts import redirect, get_object_or_404, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import TemplateView, FormView
from django.views import View
from django.core.paginator import Paginator

from core import settings
from src.services.billing.models import Invoice, Payment
from src.services.consultations.bll import get_valid_zoom_token, create_zoom_meeting
from src.services.consultations.models import AppointmentConsultation, ZoomConfig
from src.services.doctor.mixins import BookingAjaxMixin, BookingContextMixin, BookingFormMixin
from src.services.doctor.models import Doctor
from src.services.finance.bll import calculate_order_amounts_and_charges_on_completion
from src.website.filters import DoctorFilter
from src.services.doctor.bll import get_doctor_with_availability, prepare_booking_context

from django.contrib.auth.mixins import LoginRequiredMixin
from src.apps.stripe.bll import stripe
from typing import Any, Dict
from django.db.models import Count, Q, F, IntegerField, ExpressionWrapper
from src.core.models import Country
from src.services.organization.models import Organization
from src.services.doctor.models import DoctorAward, DoctorSpeciality
from src.services.appointment.models import Appointment, AppointmentTransaction
from src.services.users.models import User
from src.website.forms import DemoRequestForm


class HomeTemplateView(TemplateView):
    template_name = "website/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Provide a DoctorFilter instance for the home search form (for choices and field names)
        base_qs = Doctor.objects.select_related('user', 'doctor_department', 'organization').filter(is_active=True)
        context['doctor_filter'] = DoctorFilter(self.request.GET or None, queryset=base_qs)
        # Dynamic: top doctors (by experience desc then recent)
        context['top_doctors'] = list(
            base_qs.order_by(F('experience').desc(nulls_last=True), '-id')[:8]
        )
        # Dynamic: featured organizations with doctors count
        context['featured_orgs'] = list(
            Organization.objects.filter(is_active=True)
            .annotate(doctors_count=Count('doctors'))
            .order_by('-created_on')[:4]
        )

        # Dynamic: top specialities (by count)
        context['specialities_top'] = list(
            Doctor.objects
            .exclude(specialist__isnull=True)
            .exclude(specialist__exact='')
            .values('specialist')
            .annotate(total=Count('id'))
            .order_by('-total')[:8]
        )

        # Dynamic counters
        context['counters'] = {
            'awards': DoctorAward.objects.count(),
            'experts': Doctor.objects.count(),
            'countries': Country.objects.filter(is_active=True).count(),
            'happy_customers': User.objects.filter(role='patient').count(),
        }

        # Best Locations: group organizations by city/state/country and count doctors
        best_locations = (
            Organization.objects.filter(is_active=True)
            .values('city', 'state', 'country__id', 'country__name')
            .annotate(total_doctors=Count('doctors', distinct=True))
            .order_by('-total_doctors', 'city')[:5]
        )
        context['best_locations'] = list(best_locations)
        return context


class DoctorListTemplateView(TemplateView):
    template_name = 'website/doctor_list.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        base_qs = Doctor.objects.select_related('user', 'doctor_department')
        doctor_filter = DoctorFilter(self.request.GET, queryset=base_qs)
        paginator = Paginator(doctor_filter.qs, 12)
        page_number = self.request.GET.get('page')
        page_obj = paginator.get_page(page_number)

        context['filter'] = doctor_filter
        context['page_obj'] = page_obj
        context['total_count'] = paginator.count
        params = self.request.GET.copy()
        params.pop('page', None)
        context['querystring'] = params.urlencode()
        context['request'] = self.request
        return context


class DoctorSearchTemplateView(TemplateView):
    template_name = "website/doctor_search.html"


class OnlineConsultAndTeleMedicineTemplateView(TemplateView):
    template_name = "website/online_consultation.html"


class TelePharmacyTemplateView(TemplateView):
    template_name = "website/telepharmacy.html"

class DoctorDetailTemplateView(TemplateView):
    template_name = 'website/doctor_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        doctor_id = self.kwargs.get('doctor_id') or self.kwargs.get('pk')

        doctor = get_doctor_with_availability(doctor_id) if doctor_id else None
        context['doctor'] = doctor

        if doctor:
            # Booking-related aggregates (availability and specialties/services)
            booking_ctx = prepare_booking_context(doctor)
            context['availability_data'] = booking_ctx.get('availability_data')
            context['specialities'] = booking_ctx.get('specialities')
            context['specialities_with_services'] = booking_ctx.get('specialities_with_services')
            context['clinics'] = booking_ctx.get('clinics')

            # Additional related info
            context['experiences'] = list(doctor.experiences.all())
            context['awards'] = list(doctor.awards.all())

            # Related doctors for the carousel (same specialist)
            related_qs = (
                Doctor.objects.select_related('user')
                .filter(is_active=True, specialist=doctor.specialist)
                .exclude(id=doctor.id)[:8]
            )
            context['related_doctors'] = related_qs

        return context


class AppointmentBookingTemplateView(LoginRequiredMixin, BookingContextMixin, BookingFormMixin, TemplateView):
    template_name = 'website/booking.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        doctor_id = self.kwargs.get('doctor_id') or self.kwargs.get('pk')

        if doctor_id:
            booking_context = self.get_booking_context(doctor_id)
            context.update(booking_context)
            context['doctor_id'] = doctor_id
        else:
            context['error'] = 'No doctor specified'
            context['doctor'] = None

        return context

    def post(self, request, *args, **kwargs):
        """Handle booking form submission"""
        doctor_id = self.kwargs.get('doctor_id') or self.kwargs.get('pk')
        return self.handle_booking_submission(request, doctor_id)


class GetSpecialtyServicesView(BookingAjaxMixin, View):
    """AJAX endpoint to get services for a selected specialty"""

    def get(self, request):
        specialty_id = request.GET.get('specialty_id')

        if not specialty_id:
            return JsonResponse({'error': 'Specialty ID is required'})

        return self.get_specialty_services_response(specialty_id)


class GetAvailableSlotsView(LoginRequiredMixin, BookingAjaxMixin, View):
    """AJAX endpoint to get available time slots for a specific date"""

    def get(self, request):
        doctor_id = request.GET.get('doctor_id')
        selected_date = request.GET.get('date')

        if not doctor_id or not selected_date:
            return JsonResponse({'error': 'Doctor ID and date are required'})

        return self.get_available_slots_response(doctor_id, selected_date)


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
            print(f"✅ Appointment found: {appointment.id if appointment else 'None'}")

        if session.payment_status == "paid" and appointment:
            print("✅ Payment status is PAID, updating transaction & appointment")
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
                print(f"✅ Transaction {txn.id} marked as completed")

            if appointment.status != "accepted":
                appointment.status = "accepted"
                appointment.save(update_fields=["status"])
                print(f"✅ Appointment {appointment.id} status updated to accepted")

        # ------------------------
        # 3️⃣ Create Invoice + Payment
        # ------------------------
        if consultation_id:
            consultation = get_object_or_404(AppointmentConsultation, id=consultation_id)
            print(f"✅ Consultation found: {consultation.id}")

            invoice, created = Invoice.objects.get_or_create(
                organization = appointment.doctor.organization,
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
            print(f"✅ Payment created for invoice {invoice.id}")

            invoice.status = "paid"
            invoice.save(update_fields=["status"])
            print(f"✅ Invoice {invoice.id} marked as paid")

            consultation.payment_amount = invoice.total_amount
            consultation.save()
            print(f"✅ Consultation {consultation.id} updated with final amount")

            # ✅ Settlement logic
            calculate_order_amounts_and_charges_on_completion(invoice)
            print(f"✅ Settlement calculation done for invoice {invoice.id}")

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


class AboutTemplateView(TemplateView):
    template_name = 'website/about_us.html'


class TeleMedicineTemplateView(TemplateView):
    template_name = 'website/telemedicine.html'


class TelePharmacyTemplateView(TemplateView):
    template_name = 'website/telepharmacy.html'


class BillingTemplateView(TemplateView):
    template_name = 'website/billing.html'


class PricingTemplateView(TemplateView):
    template_name = 'website/pricing.html'


class ContactTemplateView(TemplateView):
    template_name = 'website/contact.html'


class RequestDemoView(FormView):
    template_name = "website/request_demo.html"
    form_class = DemoRequestForm
    success_url = reverse_lazy("request_demo")

    def form_valid(self, form):
        # Save to DB
        demo_request = form.save()

        # Prepare email
        subject = f"New Demo Request from {demo_request.name}"
        message = f"""
        Name: {demo_request.name}
        Email: {demo_request.email}
        Company: {demo_request.company}
        Product Interest: {demo_request.product}
        Message: {demo_request.message}
        """

        # Send email
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [settings.DEFAULT_FROM_EMAIL],
            fail_silently=False,
        )
        messages.success(self.request, "Your demo request has been submitted successfully!")
        return super().form_valid(form)
