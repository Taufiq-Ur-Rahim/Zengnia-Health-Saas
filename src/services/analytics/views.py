from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.shortcuts import redirect

from src.apps.stripe.models import StripeCustomer, PaymentMethod, Transfer, Payout, Subscription
from src.services.appointment.models import Appointment
from src.services.billing.models import Invoice, Payment, Refund, InsuranceProvider, ClaimRequest, PatientInsurance, \
    InsuranceClaim, InsurancePlan
from src.services.consultations.models import AppointmentConsultation, AppointmentConsultationNote, \
    PharmacistConsultation, PharmacistConsultationNote
from src.services.doctor.models import Doctor
from src.services.ehr.models import Prescription, Encounter, MedicalRecord, MedicalRecordDocument, Specialty, \
    RecordType, ProgressNote, CarePlan, DiagnosisTest, VitalSign, Diagnosis
from src.services.finance.models import Transaction, Charge, Withdrawal, Wallet
from src.services.telepharmacy.models import PrescriptionRequest, Pharmacy, Pharmacist, DrugInventory, \
    PrescriptionOrder, PrescriptionShipment, PrescriptionRefillRequest, BillingTransaction, DrugCategory
from src.services.users.models import User
from django.db.models import Q, F
from datetime import date, datetime, timedelta
from django.utils import timezone
from django.views.generic import TemplateView
from django.http import JsonResponse
from django.db.models import Sum
import json
from django.core.serializers.json import DjangoJSONEncoder


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'analytics/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Get time period from request (default to 7 days)
        time_period = self.request.GET.get('period', '7days')

        # Calculate date ranges based on time period
        today = timezone.now().date()
        if time_period == '7days':
            start_date = today - timedelta(days=7)
            date_format = '%Y-%m-%d'
            days = 7
        elif time_period == 'monthly':
            start_date = today - timedelta(days=30)
            date_format = '%Y-%m-%d'
            days = 30
        elif time_period == 'yearly':
            start_date = today - timedelta(days=365)
            date_format = '%Y-%m'
            days = 365
        else:  # alltime
            earliest_appointment = Appointment.objects.earliest(
                'appointment_date').appointment_date if Appointment.objects.exists() else today
            earliest_prescription = Prescription.objects.earliest(
                'created_at').created_at if Prescription.objects.exists() else today

            # Convert both to date
            if isinstance(earliest_appointment, datetime):
                earliest_appointment = earliest_appointment.date()
            if isinstance(earliest_prescription, datetime):
                earliest_prescription = earliest_prescription.date()

            earliest_date = min(earliest_appointment, earliest_prescription)
            start_date = earliest_date

            date_format = '%Y-%m'
            days = (today - start_date).days if isinstance(start_date, date) else 365

        # Generate date labels based on time period
        if time_period == '7days':
            dates = [(today - timedelta(days=i)).strftime(date_format) for i in range(days - 1, -1, -1)]
        elif time_period == 'monthly':
            dates = [(today - timedelta(days=i)).strftime(date_format) for i in range(days - 1, -1, -1)]
        elif time_period == 'yearly':
            dates = []
            for i in range(11, -1, -1):
                month_date = today - timedelta(days=30 * i)
                dates.append(month_date.strftime(date_format))
        else:  # alltime
            # Generate monthly labels for all time
            dates = []
            current = start_date
            while current <= today:
                dates.append(current.strftime(date_format))
                if time_period == 'yearly' or time_period == 'alltime':
                    # Move to next month
                    if current.month == 12:
                        current = current.replace(year=current.year + 1, month=1)
                    else:
                        current = current.replace(month=current.month + 1)
                else:
                    current += timedelta(days=1)

        # Healthcare Statistics
        total_patients = User.objects.filter(role='patient').count()

        # Get appointments based on time period
        if time_period == 'alltime':
            todays_appointments = Appointment.objects.count()
        else:
            todays_appointments = Appointment.objects.filter(
                appointment_date__date__gte=start_date
            ).count()

        active_doctors = Doctor.objects.filter(is_active=True).count()
        pending_prescriptions = Prescription.objects.filter(status='active').count()
        pending_requests = PrescriptionRequest.objects.filter(status='pending').count()
        pending_records = pending_prescriptions + pending_requests

        # Telepharmacy Statistics
        active_pharmacists = Pharmacist.objects.filter(is_active=True).count()
        total_drug_items = DrugInventory.objects.count()
        low_stock_items = DrugInventory.objects.filter(current_stock__lte=F('reorder_level')).count()
        pending_pharmacy_prescriptions = PrescriptionRequest.objects.filter(status='pending').count()
        active_orders = PrescriptionOrder.objects.exclude(status__in=['delivered', 'cancelled', 'completed']).count()
        pending_shipments = PrescriptionShipment.objects.exclude(shipment_status__in=['delivered', 'completed']).count()

        # Financial Statistics
        user = self.request.user
        wallet = Wallet.objects.filter(user=user).first()
        available_balance = wallet.balance_available if wallet else 0
        total_transactions = Transaction.objects.filter(user=user).count()
        total_withdrawals = Withdrawal.objects.filter(user=user).count()

        # Billing Statistics
        total_invoices = Invoice.objects.count()
        unpaid_invoices = Invoice.objects.filter(status='unpaid').count()
        paid_invoices = Invoice.objects.filter(status='paid').count()
        total_revenue = Payment.objects.aggregate(total=Sum('amount'))['total'] or 0
        pending_claims = InsuranceClaim.objects.filter(status__in=['draft', 'submitted', 'processing']).count()
        paid_claims = InsuranceClaim.objects.filter(status='paid').count()

        # Chart Data - Add billing data
        billing_data = self.get_billing_chart_data(start_date, time_period, dates)

        # Chart Data
        healthcare_data = self.get_healthcare_chart_data(start_date, time_period, dates)
        telepharmacy_data = self.get_telepharmacy_chart_data(start_date, time_period, dates)
        financial_data = self.get_financial_chart_data(start_date, time_period, dates, user)

        context.update({
            # Time period info
            'time_period': time_period,
            'periods': ['7days', 'monthly', 'yearly', 'alltime'],

            # Healthcare stats
            'total_patients': total_patients,
            'todays_appointments': todays_appointments,
            'active_doctors': active_doctors,
            'pending_records': pending_records,

            # Telepharmacy stats
            'active_pharmacists': active_pharmacists,
            'total_drug_items': total_drug_items,
            'low_stock_items': low_stock_items,
            'pending_pharmacy_prescriptions': pending_pharmacy_prescriptions,
            'active_orders': active_orders,
            'pending_shipments': pending_shipments,

            # Financial stats
            'available_balance': available_balance,
            'total_transactions': total_transactions,
            'total_withdrawals': total_withdrawals,

            # Chart data (serialized for JavaScript)
            'healthcare_data': json.dumps(healthcare_data, cls=DjangoJSONEncoder),
            'telepharmacy_data': json.dumps(telepharmacy_data, cls=DjangoJSONEncoder),
            'financial_data': json.dumps(financial_data, cls=DjangoJSONEncoder),
            'chart_dates': json.dumps(dates, cls=DjangoJSONEncoder),

            # Billing stats
            'total_invoices': total_invoices,
            'unpaid_invoices': unpaid_invoices,
            'paid_invoices': paid_invoices,
            'total_revenue': total_revenue,
            'pending_claims': pending_claims,
            'paid_claims': paid_claims,

            # Chart data (add billing data)
            'billing_data': json.dumps(billing_data, cls=DjangoJSONEncoder),
        })

        return context

    def get_healthcare_chart_data(self, start_date, time_period, dates):
        """Get healthcare chart data for the selected time period"""
        healthcare_data = []

        for date_label in dates:
            if time_period in ['7days', 'monthly']:
                # Daily data
                date_obj = datetime.strptime(date_label, '%Y-%m-%d').date()
                appointments = Appointment.objects.filter(appointment_date__date=date_obj).count()
                prescriptions = Prescription.objects.filter(created_at__date=date_obj).count()
            elif time_period == 'yearly':
                # Monthly data (yearly view)
                year, month = map(int, date_label.split('-'))
                appointments = Appointment.objects.filter(
                    appointment_date__year=year,
                    appointment_date__month=month
                ).count()
                prescriptions = Prescription.objects.filter(
                    created_at__year=year,
                    created_at__month=month
                ).count()
            else:  # alltime
                # Monthly data for all time
                year, month = map(int, date_label.split('-'))
                appointments = Appointment.objects.filter(
                    appointment_date__year=year,
                    appointment_date__month=month
                ).count()
                prescriptions = Prescription.objects.filter(
                    created_at__year=year,
                    created_at__month=month
                ).count()

            healthcare_data.append({
                'date': date_label,
                'appointments': appointments,
                'prescriptions': prescriptions
            })

        return healthcare_data

    def get_telepharmacy_chart_data(self, start_date, time_period, dates):
        """Get telepharmacy chart data for the selected time period"""
        telepharmacy_data = []

        for date_label in dates:
            if time_period in ['7days', 'monthly']:
                # Daily data
                date_obj = datetime.strptime(date_label, '%Y-%m-%d').date()
                orders = PrescriptionOrder.objects.filter(created_at__date=date_obj).count()
                shipments = PrescriptionShipment.objects.filter(created_at__date=date_obj).count()
            elif time_period == 'yearly':
                # Monthly data (yearly view)
                year, month = map(int, date_label.split('-'))
                orders = PrescriptionOrder.objects.filter(
                    created_at__year=year,
                    created_at__month=month
                ).count()
                shipments = PrescriptionShipment.objects.filter(
                    created_at__year=year,
                    created_at__month=month
                ).count()
            else:  # alltime
                # Monthly data for all time
                year, month = map(int, date_label.split('-'))
                orders = PrescriptionOrder.objects.filter(
                    created_at__year=year,
                    created_at__month=month
                ).count()
                shipments = PrescriptionShipment.objects.filter(
                    created_at__year=year,
                    created_at__month=month
                ).count()

            telepharmacy_data.append({
                'date': date_label,
                'orders': orders,
                'shipments': shipments
            })

        return telepharmacy_data

    def get_financial_chart_data(self, start_date, time_period, dates, user):
        """Get financial chart data for the selected time period"""
        financial_data = []

        for date_label in dates:
            if time_period in ['7days', 'monthly']:
                # Daily data
                date_obj = datetime.strptime(date_label, '%Y-%m-%d').date()
                transactions = Transaction.objects.filter(created_on__date=date_obj, user=user).count()
                amount = Transaction.objects.filter(
                    created_on__date=date_obj,
                    user=user,
                    status='completed'
                ).aggregate(total=Sum('amount'))['total'] or 0
            elif time_period == 'yearly':
                # Monthly data (yearly view)
                year, month = map(int, date_label.split('-'))
                transactions = Transaction.objects.filter(
                    created_on__year=year,
                    created_on__month=month,
                    user=user
                ).count()
                amount = Transaction.objects.filter(
                    created_on__year=year,
                    created_on__month=month,
                    user=user,
                    status='completed'
                ).aggregate(total=Sum('amount'))['total'] or 0
            else:  # alltime
                # Monthly data for all time
                year, month = map(int, date_label.split('-'))
                transactions = Transaction.objects.filter(
                    created_on__year=year,
                    created_on__month=month,
                    user=user
                ).count()
                amount = Transaction.objects.filter(
                    created_on__year=year,
                    created_on__month=month,
                    user=user,
                    status='completed'
                ).aggregate(total=Sum('amount'))['total'] or 0

            financial_data.append({
                'date': date_label,
                'transactions': transactions,
                'amount': float(amount)
            })

        return financial_data

    def get_billing_chart_data(self, start_date, time_period, dates):
        """Get billing chart data for the selected time period"""
        billing_data = []

        for date_label in dates:
            if time_period in ['7days', 'monthly']:
                # Daily data
                date_obj = datetime.strptime(date_label, '%Y-%m-%d').date()
                invoices = Invoice.objects.filter(date_issued=date_obj).count()
                revenue = Payment.objects.filter(
                    payment_date=date_obj
                ).aggregate(total=Sum('amount'))['total'] or 0
                claims = InsuranceClaim.objects.filter(
                    submitted_date=date_obj
                ).count()
            elif time_period == 'yearly':
                # Monthly data (yearly view)
                year, month = map(int, date_label.split('-'))
                invoices = Invoice.objects.filter(
                    date_issued__year=year,
                    date_issued__month=month
                ).count()
                revenue = Payment.objects.filter(
                    payment_date__year=year,
                    payment_date__month=month
                ).aggregate(total=Sum('amount'))['total'] or 0
                claims = InsuranceClaim.objects.filter(
                    submitted_date__year=year,
                    submitted_date__month=month
                ).count()
            else:  # alltime
                # Monthly data for all time
                year, month = map(int, date_label.split('-'))
                invoices = Invoice.objects.filter(
                    date_issued__year=year,
                    date_issued__month=month
                ).count()
                revenue = Payment.objects.filter(
                    payment_date__year=year,
                    payment_date__month=month
                ).aggregate(total=Sum('amount'))['total'] or 0
                claims = InsuranceClaim.objects.filter(
                    submitted_date__year=year,
                    submitted_date__month=month
                ).count()

            billing_data.append({
                'date': date_label,
                'invoices': invoices,
                'revenue': float(revenue),
                'claims': claims
            })

        return billing_data

    def get(self, request, *args, **kwargs):
        # Handle AJAX requests for period changes
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            time_period = request.GET.get('period', '7days')
            context = self.get_context_data()

            # Return JSON response for AJAX requests
            return JsonResponse({
                'healthcare_data': context['healthcare_data'],
                'telepharmacy_data': context['telepharmacy_data'],
                'financial_data': context['financial_data'],
                'billing_data': context['billing_data'],  # Add billing data
                'chart_dates': context['chart_dates']
            })

        return super().get(request, *args, **kwargs)


class PatientDashboardView(TemplateView):
    # make sure this matches your real template location
    template_name = 'analytics/patient_dashboard.html'

    # ---------- helpers ----------
    @staticmethod
    def _first_of_month(d: date) -> date:
        return d.replace(day=1)

    @staticmethod
    def _add_months(d: date, months: int) -> date:
        """Add (or subtract) months to a date safely, returning first of target month."""
        y = d.year + (d.month - 1 + months) // 12
        m = (d.month - 1 + months) % 12 + 1
        return date(y, m, 1)

    def _last_12_month_labels(self, today: date):
        """Return labels for the last 12 calendar months inclusive: ['YYYY-MM', ...] oldest->newest."""
        start = self._add_months(self._first_of_month(today), -11)
        labels = []
        cur = start
        for i in range(12):
            labels.append(cur.strftime('%Y-%m'))
            cur = self._add_months(cur, 1)
        return labels

    def _alltime_month_labels(self, start_date: date, today: date):
        """Monthly labels from start_date..today inclusive, first-of-month stepping."""
        labels = []
        cur = self._first_of_month(start_date)
        end = self._first_of_month(today)
        while cur <= end:
            labels.append(cur.strftime('%Y-%m'))
            cur = self._add_months(cur, 1)
        return labels

    # ---------- main ----------
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        # period (default 7days)
        time_period = self.request.GET.get('period', '7days')

        today = timezone.now().date()

        if time_period == '7days':
            start_date = today - timedelta(days=6)  # include today; makes 7 labels total
            date_format = '%Y-%m-%d'
            dates = [(start_date + timedelta(days=i)).strftime(date_format) for i in range(7)]

        elif time_period == 'monthly':
            start_date = today - timedelta(days=29)  # last 30 days inclusive
            date_format = '%Y-%m-%d'
            dates = [(start_date + timedelta(days=int(i))).strftime(date_format) for i in range(30)]

        elif time_period == 'yearly':
            # precise last 12 calendar months
            start_date = self._add_months(self._first_of_month(today), -11)
            date_format = '%Y-%m'
            dates = self._last_12_month_labels(today)

        else:  # alltime
            # start from user joined (fallback 12 months)
            joined = getattr(user, 'date_joined', None)
            if joined:
                start_date = joined.date()
            else:
                start_date = self._add_months(self._first_of_month(today), -11)
            date_format = '%Y-%m'
            dates = self._alltime_month_labels(start_date, today)

        # ---------- Patient-specific Statistics ----------
        total_appointments = Appointment.objects.filter(patient=user).count()
        upcoming_appointments = Appointment.objects.filter(
            patient=user, appointment_date__gte=timezone.now(), status='accepted'
        ).count()

        total_prescriptions = Prescription.objects.filter(patient=user).count()
        active_prescriptions = Prescription.objects.filter(patient=user, status='active').count()

        prescription_orders = PrescriptionOrder.objects.filter(
            prescription_request__encounter__patient=user
        )
        active_orders = prescription_orders.exclude(
            status__in=['delivered', 'cancelled', 'completed']
        ).count()

        total_invoices = Invoice.objects.filter(patient=user).count()
        unpaid_invoices = Invoice.objects.filter(patient=user, status='unpaid').count()
        paid_invoices = Invoice.objects.filter(patient=user, status='paid').count()

        pending_claims = InsuranceClaim.objects.filter(
            invoice__patient=user, status__in=['draft', 'submitted', 'processing']
        ).count()
        paid_claims = InsuranceClaim.objects.filter(
            invoice__patient=user, status='paid'
        ).count()

        medical_records = MedicalRecord.objects.filter(patient=user).count()
        diagnoses = Diagnosis.objects.filter(encounter__patient=user).count()

        # ---------- Chart Data ----------
        appointment_data = self.get_appointment_chart_data(user, start_date, time_period, dates)
        prescription_data = self.get_prescription_chart_data(user, start_date, time_period, dates)
        billing_data = self.get_billing_chart_data(user, start_date, time_period, dates)

        context.update({
            'time_period': time_period,
            'periods': ['7days', 'monthly', 'yearly', 'alltime'],

            'total_appointments': total_appointments,
            'upcoming_appointments': upcoming_appointments,

            'total_prescriptions': total_prescriptions,
            'active_prescriptions': active_prescriptions,
            'active_orders': active_orders,

            'total_invoices': total_invoices,
            'unpaid_invoices': unpaid_invoices,
            'paid_invoices': paid_invoices,
            'pending_claims': pending_claims,
            'paid_claims': paid_claims,

            'medical_records': medical_records,
            'diagnoses': diagnoses,

            'appointment_data': json.dumps(appointment_data, cls=DjangoJSONEncoder),
            'prescription_data': json.dumps(prescription_data, cls=DjangoJSONEncoder),
            'billing_data': json.dumps(billing_data, cls=DjangoJSONEncoder),
            'chart_dates': json.dumps(dates, cls=DjangoJSONEncoder),

        })
        return context

    def get_appointment_chart_data(self, user, start_date, time_period, dates):
        rows = []
        for label in dates:
            if time_period in ['7days', 'monthly']:
                d = datetime.strptime(label, '%Y-%m-%d').date()
                count = Appointment.objects.filter(patient=user, appointment_date__date=d).count()
            else:  # yearly, alltime => monthly
                y, m = map(int, label.split('-'))
                count = Appointment.objects.filter(
                    patient=user, appointment_date__year=y, appointment_date__month=m
                ).count()

            rows.append({'date': label, 'appointments': count})
        return rows

    def get_prescription_chart_data(self, user, start_date, time_period, dates):
        rows = []
        for label in dates:
            if time_period in ['7days', 'monthly']:
                d = datetime.strptime(label, '%Y-%m-%d').date()
                count = Prescription.objects.filter(patient=user, created_at__date=d).count()
            else:
                y, m = map(int, label.split('-'))
                count = Prescription.objects.filter(
                    patient=user, created_at__year=y, created_at__month=m
                ).count()

            rows.append({'date': label, 'prescriptions': count})
        return rows

    def get_billing_chart_data(self, user, start_date, time_period, dates):
        rows = []
        for label in dates:
            if time_period in ['7days', 'monthly']:
                d = datetime.strptime(label, '%Y-%m-%d').date()
                invoices = Invoice.objects.filter(patient=user, date_issued=d).count()
                payments = Payment.objects.filter(invoice__patient=user, payment_date=d) \
                               .aggregate(total=Sum('amount'))['total'] or 0
            else:
                y, m = map(int, label.split('-'))
                invoices = Invoice.objects.filter(
                    patient=user, date_issued__year=y, date_issued__month=m
                ).count()
                payments = Payment.objects.filter(
                    invoice__patient=user, payment_date__year=y, payment_date__month=m
                ).aggregate(total=Sum('amount'))['total'] or 0

            rows.append({'date': label, 'invoices': invoices, 'payments': float(payments)})
        return rows

    def get(self, request, *args, **kwargs):
        # AJAX: return only chart payloads for the requested period
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            # Ensure period in this request is honored
            context = self.get_context_data()
            return JsonResponse({
                'appointment_data': context['appointment_data'],
                'prescription_data': context['prescription_data'],
                'billing_data': context['billing_data'],
                'chart_dates': context['chart_dates'],
            })
        return super().get(request, *args, **kwargs)

    def render_to_response(self, context, **response_kwargs):
        """Return JSON if this is an AJAX request, otherwise render HTML."""
        if self.request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({
                "chart_dates": json.dumps(context['chart_dates']),
                "appointment_data": json.dumps(context['appointment_data']),
                "prescription_data": json.dumps(context['prescription_data']),
                "billing_data": json.dumps(context['billing_data']),
            })
        return super().render_to_response(context, **response_kwargs)


class TelemedicineTemplateView(LoginRequiredMixin, TemplateView):
    template_name = 'analytics/telemedicine.html'
    subscription_type = "telemedicine"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        organization = self.request.user.get_organization()
        today = timezone.now().date()
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)

        # Get latest 5 encounters
        latest_encounters = Encounter.objects.filter(
            doctor__organization=organization
        ).select_related('patient', 'doctor', 'doctor__user').order_by('-encounter_date')[:5]

        # Get latest 5 appointments
        latest_appointments = Appointment.objects.filter(
            doctor__organization=organization
        ).select_related('patient', 'doctor', 'doctor__user').order_by('-appointment_date')[:5]

        # Get latest 5 prescription requests
        latest_prescription_requests = PrescriptionRequest.objects.filter(
            encounter__doctor__organization=organization
        ).select_related('encounter', 'encounter__doctor').order_by('-created_at')[:5]

        # Get patient demographics (age groups) with template-friendly keys
        patient_age_groups = {
            'age_0_18': User.objects.filter(
                role='patient',
                organization_memberships__organization=organization,
                date_of_birth__lte=today - timedelta(days=18 * 365),
                date_of_birth__gt=today - timedelta(days=100 * 365)
            ).count() or 0,
            'age_19_35': User.objects.filter(
                role='patient',
                organization_memberships__organization=organization,
                date_of_birth__lte=today - timedelta(days=35 * 365),
                date_of_birth__gt=today - timedelta(days=19 * 365)
            ).count() or 0,
            'age_36_50': User.objects.filter(
                role='patient',
                organization_memberships__organization=organization,
                date_of_birth__lte=today - timedelta(days=50 * 365),
                date_of_birth__gt=today - timedelta(days=36 * 365)
            ).count() or 0,
            'age_51_plus': User.objects.filter(
                role='patient',
                organization_memberships__organization=organization,
                date_of_birth__lte=today - timedelta(days=51 * 365)
            ).count() or 0,
        }

        # Get appointment trends for the chart (last 7 days)
        appointment_trends = []
        for i in range(6, -1, -1):
            date = today - timedelta(days=i)
            count = Appointment.objects.filter(
                appointment_date__date=date,
                doctor__organization=organization
            ).count()
            appointment_trends.append({
                'date': date.strftime('%Y-%m-%d'),
                'count': count
            })

        # Get prescription request trends for the chart (last 7 days)
        prescription_request_trends = []
        for i in range(6, -1, -1):
            date = today - timedelta(days=i)
            count = PrescriptionRequest.objects.filter(
                created_at__date=date,
                encounter__doctor__organization=organization
            ).count()
            prescription_request_trends.append({
                'date': date.strftime('%Y-%m-%d'),
                'count': count
            })

        context.update({
            'latest_encounters': latest_encounters,
            'latest_appointments': latest_appointments,
            'latest_prescription_requests': latest_prescription_requests,
            'patient_age_groups': patient_age_groups,
            'appointment_trends': appointment_trends,
            'prescription_request_trends': prescription_request_trends,
        })

        return context

    def calculate_percentage_increase(self, old_value, new_value):
        if old_value == 0:
            return 100 if new_value > 0 else 0
        return round(((new_value - old_value) / old_value) * 100)

    def calculate_percentage_decrease(self, old_value, new_value):
        if old_value == 0:
            return 100 if new_value > 0 else 0
        return round(((old_value - new_value) / old_value) * 100)

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('users:cross-auth')

        if getattr(request.user, "role", None) == "patient":
            return super().dispatch(request, *args, **kwargs)

        if self.subscription_type is None:
            return super().dispatch(request, *args, **kwargs)

        org_owner = request.user.get_org_owner()
        stripe_customer = StripeCustomer.objects.filter(user=org_owner).first()
        if not stripe_customer:
            return self._redirect_missing_subscription(request)

        # Get all subscriptions of the requested type
        subscriptions = Subscription.objects.filter(
            customer=stripe_customer,
            price__subscription_category=self.subscription_type
        )

        # Check if any subscription has access
        has_access = False
        for subscription in subscriptions:
            access, _ = subscription.has_access()  # Use the simple has_access method
            if access:
                has_access = True
                break  # Stop checking once we find one with access

        if not has_access:
            if subscriptions.exists():
                first_sub = subscriptions.first()
                messages.error(
                    request,
                    f'{self.subscription_type} subscription is not active, '
                    f'please check your subscription.'
                )
            else:
                # No subscription found
                return self._redirect_missing_subscription(request)

            return redirect("stripe:subscription_list")

        return super().dispatch(request, *args, **kwargs)

    def _redirect_missing_subscription(self, request):
        if request.user.role == "owner":
            messages.error(request, f"Your {self.subscription_type} subscription is missing.")
            return redirect("stripe:subscription_list")
        else:
            messages.error(
                request,
                f'You do not have an active {self.subscription_type} subscription yet. '
                f'Please contact your system admin.'
            )
            return redirect("stripe:subscription-error")


class TelepharmaTemplateView(LoginRequiredMixin, TemplateView):
    template_name = 'analytics/telepharma.html'
    subscription_type = "telepharmacy"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Get the user's organization
        organization = self.request.user.get_organization()
        pharmacy = self.request.user.get_pharmacy()

        # Calculate statistics
        today = timezone.now().date()
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)

        # Pharmacy statistics
        total_pharmacies = Pharmacy.objects.filter(is_active=True).count()

        # Pharmacist statistics
        active_pharmacists = Pharmacist.objects.filter(is_active=True, pharmacy=pharmacy).count()
        new_pharmacists = Pharmacist.objects.filter(
            created_at__date__gte=month_ago,
            pharmacy=pharmacy
        ).count()

        # Drug inventory statistics
        total_drug_items = DrugInventory.objects.filter(pharmacy=pharmacy).count()
        low_stock_items = DrugInventory.objects.filter(
            current_stock__lte=models.F('reorder_level'),
            pharmacy=pharmacy
        ).count()
        expired_items = DrugInventory.objects.filter(
            expiry_date__lt=today,
            pharmacy=pharmacy
        ).count()

        # Prescription requests
        pending_prescriptions = PrescriptionRequest.objects.filter(
            status='pending',
            pharmacy=pharmacy
        ).count()
        total_prescription_requests = PrescriptionRequest.objects.filter(
            pharmacy=pharmacy
        ).count()

        # Prescription orders
        active_orders = PrescriptionOrder.objects.exclude(
            status__in=['delivered', 'cancelled', 'completed']
        ).filter(pharmacy=pharmacy).count()
        total_orders = PrescriptionOrder.objects.filter(pharmacy=pharmacy).count()

        # Shipments
        pending_shipments = PrescriptionShipment.objects.exclude(
            shipment_status__in=['delivered', 'completed']
        ).filter(order__pharmacy=pharmacy).count()
        in_transit_shipments = PrescriptionShipment.objects.filter(
            shipment_status='in_transit',
            order__pharmacy=pharmacy
        ).count()

        # Refill requests
        pending_refills = PrescriptionRefillRequest.objects.filter(
            status='pending',
            pharmacy=pharmacy
        ).count()

        # Billing transactions
        pending_payments = BillingTransaction.objects.filter(
            status='pending',
            order__pharmacy=pharmacy
        ).count()
        total_revenue = BillingTransaction.objects.filter(
            status='completed',
            order__pharmacy=pharmacy
        ).aggregate(total=Sum('amount'))['total'] or 0

        # Consultations
        weekly_consultations = PharmacistConsultation.objects.filter(
            created_at__date__gte=week_ago,
            pharmacist__pharmacy=pharmacy
        ).count()
        consultation_notes = PharmacistConsultationNote.objects.filter(
            consultation__pharmacist__pharmacy=pharmacy
        ).count()

        # Drug categories
        drug_categories = DrugCategory.objects.filter(pharmacy=pharmacy).count()

        # Get latest data for tables
        # Low stock products (5 items)
        low_stock_products = DrugInventory.objects.filter(
            current_stock__lte=models.F('reorder_level'),
            pharmacy=pharmacy,
            is_active=True
        ).select_related('drug', 'category')[:5]

        # Latest prescription requests (5 items)
        latest_prescription_requests = PrescriptionRequest.objects.filter(
            pharmacy=pharmacy
        ).select_related('encounter', 'encounter__patient').order_by('-created_at')[:5]

        # Latest orders (5 items)
        latest_orders = PrescriptionOrder.objects.filter(
            pharmacy=pharmacy
        ).select_related('prescription_request').order_by('-created_at')[:5]

        # Get trends for charts
        # Order trends for the chart (last 7 days)
        order_trends = []
        for i in range(6, -1, -1):
            date = today - timedelta(days=i)
            count = PrescriptionOrder.objects.filter(
                created_at__date=date,
                pharmacy=pharmacy
            ).count()
            order_trends.append({
                'date': date.strftime('%Y-%m-%d'),
                'count': count
            })

        # Prescription request trends for the chart (last 7 days)
        prescription_request_trends = []
        for i in range(6, -1, -1):
            date = today - timedelta(days=i)
            count = PrescriptionRequest.objects.filter(
                created_at__date=date,
                pharmacy=pharmacy
            ).count()
            prescription_request_trends.append({
                'date': date.strftime('%Y-%m-%d'),
                'count': count
            })

        # Consultation trends for the chart (last 7 days)
        consultation_trends = []
        for i in range(6, -1, -1):
            date = today - timedelta(days=i)
            count = PharmacistConsultation.objects.filter(
                created_at__date=date,
                pharmacist__pharmacy=pharmacy
            ).count()
            consultation_trends.append({
                'date': date.strftime('%Y-%m-%d'),
                'count': count
            })

        # Patient demographics (age groups)
        patient_age_groups = {
            'age_0_18': User.objects.filter(
                role='patient',
                organization_memberships__organization=organization,
                date_of_birth__lte=today - timedelta(days=18 * 365),
                date_of_birth__gt=today - timedelta(days=100 * 365)
            ).count() or 0,
            'age_19_35': User.objects.filter(
                role='patient',
                organization_memberships__organization=organization,
                date_of_birth__lte=today - timedelta(days=35 * 365),
                date_of_birth__gt=today - timedelta(days=19 * 365)
            ).count() or 0,
            'age_36_50': User.objects.filter(
                role='patient',
                organization_memberships__organization=organization,
                date_of_birth__lte=today - timedelta(days=50 * 365),
                date_of_birth__gt=today - timedelta(days=36 * 365)
            ).count() or 0,
            'age_51_plus': User.objects.filter(
                role='patient',
                organization_memberships__organization=organization,
                date_of_birth__lte=today - timedelta(days=51 * 365)
            ).count() or 0,
        }

        context.update({
            'total_pharmacies': total_pharmacies,
            'active_pharmacists': active_pharmacists,
            'new_pharmacists': new_pharmacists,
            'total_drug_items': total_drug_items,
            'low_stock_items': low_stock_items,
            'expired_items': expired_items,
            'pending_prescriptions': pending_prescriptions,
            'total_prescription_requests': total_prescription_requests,
            'active_orders': active_orders,
            'total_orders': total_orders,
            'pending_shipments': pending_shipments,
            'in_transit_shipments': in_transit_shipments,
            'pending_refills': pending_refills,
            'pending_payments': pending_payments,
            'total_revenue': total_revenue,
            'weekly_consultations': weekly_consultations,
            'consultation_notes': consultation_notes,
            'drug_categories': drug_categories,

            # New data for tables
            'low_stock_products': low_stock_products,
            'latest_prescription_requests': latest_prescription_requests,
            'latest_orders': latest_orders,

            # Data for charts
            'order_trends': order_trends,
            'prescription_request_trends': prescription_request_trends,
            'consultation_trends': consultation_trends,
            'patient_age_groups': patient_age_groups,
        })

        return context

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('users:cross-auth')

        if getattr(request.user, "role", None) == "patient":
            return super().dispatch(request, *args, **kwargs)

        if self.subscription_type is None:
            return super().dispatch(request, *args, **kwargs)

        org_owner = request.user.get_org_owner()
        stripe_customer = StripeCustomer.objects.filter(user=org_owner).first()
        if not stripe_customer:
            return self._redirect_missing_subscription(request)

        # Get all subscriptions of the requested type
        subscriptions = Subscription.objects.filter(
            customer=stripe_customer,
            price__subscription_category=self.subscription_type
        )

        # Check if any subscription has access
        has_access = False
        for subscription in subscriptions:
            access, _ = subscription.has_access()  # Use the simple has_access method
            if access:
                has_access = True
                break  # Stop checking once we find one with access

        if not has_access:
            if subscriptions.exists():
                first_sub = subscriptions.first()
                messages.error(
                    request,
                    f'{self.subscription_type} subscription is not active, '
                    f'please check your subscription.'
                )
            else:
                # No subscription found
                return self._redirect_missing_subscription(request)

            return redirect("stripe:subscription_list")

        return super().dispatch(request, *args, **kwargs)

    def _redirect_missing_subscription(self, request):
        if request.user.role == "owner":
            messages.error(request, f"Your {self.subscription_type} subscription is missing.")
            return redirect("stripe:subscription_list")
        else:
            messages.error(
                request,
                f'You do not have an active {self.subscription_type} subscription yet. '
                f'Please contact your system admin.'
            )
            return redirect("stripe:subscription-error")


class MedicalBillingTemplateView(LoginRequiredMixin, TemplateView):
    template_name = 'analytics/billing_software.html'
    subscription_type = "billing"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Get the user's organization
        organization = self.request.user.get_organization()

        # Calculate statistics
        today = timezone.now().date()
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)

        # Invoice statistics
        total_invoices = Invoice.objects.filter(organization=organization).count()
        unpaid_invoices = Invoice.objects.filter(status='unpaid', organization=organization).count()
        partially_paid_invoices = Invoice.objects.filter(status='partially_paid', organization=organization).count()

        # Payment statistics
        total_payments = Payment.objects.filter(invoice__organization=organization).count()
        today_payments = Payment.objects.filter(
            payment_date=today,
            invoice__organization=organization
        ).aggregate(total=Sum('amount'))['total'] or 0

        # Revenue statistics
        total_revenue = Payment.objects.filter(
            invoice__organization=organization
        ).aggregate(total=Sum('amount'))['total'] or 0

        pending_payments = Invoice.objects.filter(
            Q(status='unpaid') | Q(status='partially_paid'),
            organization=organization
        ).aggregate(total=Sum('total_amount'))['total'] or 0

        # Refund statistics
        pending_refunds = Refund.objects.filter(
            status='requested',
            invoice__organization=organization
        ).count()

        total_refunds = Refund.objects.filter(
            invoice__organization=organization
        ).count()

        # Insurance statistics
        insurance_providers = InsuranceProvider.objects.filter(is_active=True).count()
        insurance_plans = InsurancePlan.objects.filter(is_active=True).count()

        # Claim statistics
        pending_claims = ClaimRequest.objects.filter(
            status='pending',
            invoice__organization=organization
        ).count()

        total_claims = ClaimRequest.objects.filter(
            invoice__organization=organization
        ).count()

        # Patient insurance statistics
        patient_insurances = PatientInsurance.objects.filter(is_active=True).count()
        verification_needed = PatientInsurance.objects.filter(
            Q(valid_until__lt=today) | Q(valid_until__isnull=True),
            patient__organization_memberships__organization=organization
        ).count()

        # Insurance claim statistics
        insurance_claims = InsuranceClaim.objects.filter(
            invoice__organization=organization
        ).count()

        outstanding_claims = InsuranceClaim.objects.exclude(
            status__in=['paid', 'closed', 'denied']
        ).filter(
            invoice__organization=organization
        ).aggregate(total=Sum('amount_claimed'))['total'] or 0

        # Get latest data for tables
        # Latest claim requests (5 items)
        latest_claim_requests = ClaimRequest.objects.filter(
            invoice__organization=organization
        ).select_related('patient', 'invoice', 'insurance').order_by('-created_at')[:5]

        # Latest payments (5 items)
        latest_payments = Payment.objects.filter(
            invoice__organization=organization
        ).select_related('invoice', 'invoice__patient').order_by('-payment_date')[:5]

        # Latest insurance claims (5 items)
        latest_insurance_claims = InsuranceClaim.objects.filter(
            invoice__organization=organization
        ).select_related('invoice', 'patient_insurance').order_by('-created_at')[:5]

        # Get trends for charts
        # Claim request trends for the chart (last 7 days)
        claim_request_trends = []
        for i in range(6, -1, -1):
            date = today - timedelta(days=i)
            count = ClaimRequest.objects.filter(
                created_at__date=date,
                invoice__organization=organization
            ).count()
            claim_request_trends.append({
                'date': date.strftime('%Y-%m-%d'),
                'count': count
            })

        # Insurance claim trends for the chart (last 7 days)
        insurance_claim_trends = []
        for i in range(6, -1, -1):
            date = today - timedelta(days=i)
            count = InsuranceClaim.objects.filter(
                created_at__date=date,
                invoice__organization=organization
            ).count()
            insurance_claim_trends.append({
                'date': date.strftime('%Y-%m-%d'),
                'count': count
            })

        # Payment trends for the chart (last 7 days)
        payment_trends = []
        for i in range(6, -1, -1):
            date = today - timedelta(days=i)
            total = Payment.objects.filter(
                payment_date=date,
                invoice__organization=organization
            ).aggregate(total=Sum('amount'))['total'] or 0
            payment_trends.append({
                'date': date.strftime('%Y-%m-%d'),
                'amount': float(total)
            })

        # Patient demographics (age groups)
        patient_age_groups = {
            'age_0_18': User.objects.filter(
                role='patient',
                organization_memberships__organization=organization,
                date_of_birth__lte=today - timedelta(days=18 * 365),
                date_of_birth__gt=today - timedelta(days=100 * 365)
            ).count() or 0,
            'age_19_35': User.objects.filter(
                role='patient',
                organization_memberships__organization=organization,
                date_of_birth__lte=today - timedelta(days=35 * 365),
                date_of_birth__gt=today - timedelta(days=19 * 365)
            ).count() or 0,
            'age_36_50': User.objects.filter(
                role='patient',
                organization_memberships__organization=organization,
                date_of_birth__lte=today - timedelta(days=50 * 365),
                date_of_birth__gt=today - timedelta(days=36 * 365)
            ).count() or 0,
            'age_51_plus': User.objects.filter(
                role='patient',
                organization_memberships__organization=organization,
                date_of_birth__lte=today - timedelta(days=51 * 365)
            ).count() or 0,
        }

        context.update({
            'total_invoices': total_invoices,
            'unpaid_invoices': unpaid_invoices,
            'partially_paid_invoices': partially_paid_invoices,
            'total_payments': total_payments,
            'today_payments': today_payments,
            'total_revenue': total_revenue,
            'pending_payments': pending_payments,
            'pending_refunds': pending_refunds,
            'total_refunds': total_refunds,
            'insurance_providers': insurance_providers,
            'insurance_plans': insurance_plans,
            'pending_claims': pending_claims,
            'total_claims': total_claims,
            'patient_insurances': patient_insurances,
            'verification_needed': verification_needed,
            'insurance_claims': insurance_claims,
            'outstanding_claims': outstanding_claims,

            # New data for tables
            'latest_claim_requests': latest_claim_requests,
            'latest_payments': latest_payments,
            'latest_insurance_claims': latest_insurance_claims,

            # Data for charts
            'claim_request_trends': claim_request_trends,
            'insurance_claim_trends': insurance_claim_trends,
            'payment_trends': payment_trends,
            'patient_age_groups': patient_age_groups,
        })

        return context

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('users:cross-auth')

        if getattr(request.user, "role", None) == "patient":
            return super().dispatch(request, *args, **kwargs)

        if self.subscription_type is None:
            return super().dispatch(request, *args, **kwargs)

        org_owner = request.user.get_org_owner()
        stripe_customer = StripeCustomer.objects.filter(user=org_owner).first()
        if not stripe_customer:
            return self._redirect_missing_subscription(request)

        # Get all subscriptions of the requested type
        subscriptions = Subscription.objects.filter(
            customer=stripe_customer,
            price__subscription_category=self.subscription_type
        )

        # Check if any subscription has access
        has_access = False
        for subscription in subscriptions:
            access, _ = subscription.has_access()  # Use the simple has_access method
            if access:
                has_access = True
                break  # Stop checking once we find one with access

        if not has_access:
            if subscriptions.exists():
                first_sub = subscriptions.first()
                messages.error(
                    request,
                    f'{self.subscription_type} subscription is not active, '
                    f'please check your subscription.'
                )
            else:
                # No subscription found
                return self._redirect_missing_subscription(request)

            return redirect("stripe:subscription_list")

        return super().dispatch(request, *args, **kwargs)

    def _redirect_missing_subscription(self, request):
        if request.user.role == "owner":
            messages.error(request, f"Your {self.subscription_type} subscription is missing.")
            return redirect("stripe:subscription_list")
        else:
            messages.error(
                request,
                f'You do not have an active {self.subscription_type} subscription yet. '
                f'Please contact your system admin.'
            )
            return redirect("stripe:subscription-error")

class WalletTemplateView(LoginRequiredMixin, TemplateView):
    template_name = 'analytics/wallet.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Calculate statistics
        today = timezone.now().date()
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)

        # Get current user's wallet
        user = self.request.user
        wallet = Wallet.objects.filter(user=user).first() or Wallet(
            balance_available=0,
            balance_pending=0,
            total_earnings=0,
            total_withdrawals=0,
            stripe_is_active=False,
            connect_available_balance=0,
            connect_pending_balance=0,
        )

        # Wallet statistics
        available_balance = wallet.balance_available if wallet else 0
        pending_balance = wallet.balance_pending if wallet else 0
        total_earnings = wallet.total_earnings if wallet else 0
        total_withdrawals = wallet.total_withdrawals if wallet else 0

        # Transaction statistics
        total_transactions = Transaction.objects.filter(user=user).count()
        today_transactions = Transaction.objects.filter(
            user=user, created_on__date=today
        ).count()
        pending_transactions = Transaction.objects.filter(
            user=user, status='pending'
        ).count()

        # Charge statistics
        total_charges = Charge.objects.filter(user=user).count()
        pending_charges = Charge.objects.filter(
            user=user, status='pending'
        ).count()
        completed_charges = Charge.objects.filter(
            user=user, status='completed'
        ).count()

        # Withdrawal statistics
        total_withdrawals_count = Withdrawal.objects.filter(user=user).count()
        pending_withdrawals = Withdrawal.objects.filter(
            user=user, status='pending'
        ).count()
        completed_withdrawals = Withdrawal.objects.filter(
            user=user, status='accepted'
        ).count()

        # Stripe statistics
        stripe_customer = StripeCustomer.objects.filter(user=user).first()
        payment_methods_count = PaymentMethod.objects.filter(
            stripe_customer=stripe_customer
        ).count() if stripe_customer else 0

        # Transfer statistics
        total_transfers = Transfer.objects.filter(user=user).count()
        transfer_amount = Transfer.objects.filter(
            user=user
        ).aggregate(total=Sum('amount'))['total'] or 0

        # Payout statistics
        total_payouts = Payout.objects.filter(user=user).count()
        payout_amount = Payout.objects.filter(
            user=user, status='paid'
        ).aggregate(total=Sum('amount'))['total'] or 0
        from src.apps.stripe.models import Refund
        # Refund statistics
        total_refunds = Refund.objects.filter(
            content_type=ContentType.objects.get_for_model(user),
            object_id=user.id
        ).count()
        refund_amount = Refund.objects.filter(
            content_type=ContentType.objects.get_for_model(user),
            object_id=user.id,
            status='succeeded'
        ).aggregate(total=Sum('amount'))['total'] or 0

        context.update({
            'available_balance': available_balance,
            'pending_balance': pending_balance,
            'total_earnings': total_earnings,
            'total_withdrawals_amount': total_withdrawals,
            'total_transactions': total_transactions,
            'today_transactions': today_transactions,
            'pending_transactions': pending_transactions,
            'total_charges': total_charges,
            'pending_charges': pending_charges,
            'completed_charges': completed_charges,
            'total_withdrawals_count': total_withdrawals_count,
            'pending_withdrawals': pending_withdrawals,
            'completed_withdrawals': completed_withdrawals,
            'payment_methods_count': payment_methods_count,
            'total_transfers': total_transfers,
            'transfer_amount': transfer_amount,
            'total_payouts': total_payouts,
            'payout_amount': payout_amount,
            'total_refunds': total_refunds,
            'refund_amount': refund_amount,
            'has_stripe_customer': stripe_customer is not None,
            'stripe_connected': wallet.stripe_is_active if wallet else False,
            'stripe_connect_balance': wallet.connect_available_balance,
            'stripe_connect_pending_balance': wallet.connect_pending_balance,
        })

        return context
