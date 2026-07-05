from datetime import datetime, timedelta
import calendar
from itertools import chain
import json
from django.utils import timezone
from django.conf import settings
from src.apps.stripe.bll import stripe
from django.urls import reverse
from django.db import transaction, IntegrityError  # NEW

from src.services.consultations.models import AppointmentConsultation
from src.services.doctor.models import DoctorServices


def get_doctor_availability(doctor, start_date, days_ahead):
    """Get doctor's availability for the specified date range"""
    availability = {}
    current_time = datetime.now().time()

    for i in range(days_ahead):
        check_date = start_date + timedelta(days=i)
        key = check_date.isoformat()
        day_name = calendar.day_name[check_date.weekday()]

        if doctor.holidays.filter(date=check_date).exists():
            availability[key] = {'available': False, 'reason': 'Holiday', 'slots': []}
            continue

        day_availability = doctor.availability_set.filter(day_of_week=day_name).first()
        if not day_availability:
            availability[key] = {'available': False, 'reason': 'No availability set', 'slots': []}
            continue

        slots = generate_time_slots(
            doctor,
            day_availability,
            check_date,
            current_time if check_date == start_date else None
        )

        availability[key] = {
            'available': bool(slots),
            'reason': 'Available' if slots else 'No slots available',
            'slots': slots,
            'day_name': day_name
        }

    return availability


def generate_time_slots(doctor, day_availability, date, current_time=None):
    """Generate available time slots for a specific day"""
    slots = []
    slot_duration = timedelta(minutes=day_availability.per_patient_time)
    current_slot = datetime.combine(date, day_availability.start_time)
    end_time = datetime.combine(date, day_availability.end_time)

    # If it's today, start from current time + 30 minutes buffer
    if current_time and date == datetime.now().date():
        min_start_time = datetime.combine(date, current_time) + timedelta(minutes=30)
        if current_slot < min_start_time:
            current_slot = min_start_time
            # Round to nearest slot
            minutes_diff = current_slot.minute % day_availability.per_patient_time
            if minutes_diff:
                current_slot += timedelta(minutes=day_availability.per_patient_time - minutes_diff)

    while current_slot + slot_duration <= end_time:
        # Check if this time conflicts with breaks
        if not is_break_time(doctor, current_slot, date):
            t = current_slot.time()
            slots.append({
                'time': t.strftime('%H:%M'),
                'display_time': t.strftime('%I:%M %p'),
                'available': True,
                'datetime': current_slot.isoformat()
            })
        current_slot += slot_duration

    return slots


def is_break_time(doctor, slot_time, date):
    """Check if the given slot time conflicts with doctor's breaks"""
    t = slot_time.time()
    daily = doctor.breaks.filter(type='every_day')
    single = doctor.breaks.filter(type='single_day', date=date)
    return any(b.start_time <= t <= b.end_time for b in chain(daily, single))


def get_doctor_with_availability(doctor_id):
    """Get doctor with all related availability data"""
    from src.services.doctor.models import Doctor
    try:
        return Doctor.objects.select_related(
            'user', 'organization', 'doctor_department'
        ).prefetch_related(
            'doctor_services', 'clinics', 'availability_set', 'breaks', 'holidays'
        ).get(id=doctor_id, is_active=True)
    except Doctor.DoesNotExist:
        return None


def prepare_booking_context(doctor):
    """Prepare context data for booking view"""
    if not doctor:
        return {'error': 'Doctor not found or inactive', 'doctor': None}

    today = datetime.now().date()
    availability_data = get_doctor_availability(doctor, today, 30)

    return {
        'doctor': doctor,
        'availability_data': availability_data,
        'clinics': doctor.clinics.all(),
    }


def calculate_booking_cost(doctor, services_data):
    """Calculate total cost for booking.
    Only trust server-side pricing; ignore client-submitted prices.
    """
    total_cost = float(doctor.appointment_fee) if doctor.appointment_fee else 0.0
    total_cost = 0.0
    service_ids = []

    # Extract IDs only, ignore client prices
    if services_data:
        for s in services_data:
            if isinstance(s, dict) and s.get('id'):
                service_ids.append(s.get('id'))
            elif isinstance(s, (int, str)):
                service_ids.append(s)

    if service_ids:
        for svc in DoctorServices.objects.filter(id__in=service_ids, doctor=doctor, is_active=True):
            if svc.price:
                total_cost += float(svc.price)

    return total_cost


def validate_booking_data(request_data):
    required_fields = [
        # 'selected_specialty',  # REMOVED: specialty no longer required
        'selected_date', 'selected_time',
        'first_name', 'last_name', 'phone_number', 'email'
    ]

    errors = [
        f'{f.replace("_", " ").title()} is required'
        for f in required_fields if not request_data.get(f)
    ]

    email = request_data.get('email')
    if email and '@' not in email:
        errors.append('Please enter a valid email address')

    appointment_date = request_data.get('appointment_date')
    if appointment_date:
        try:
            date_obj = datetime.strptime(appointment_date, '%Y-%m-%d').date()
            if date_obj < datetime.now().date():
                errors.append('Appointment date cannot be in the past')
        except ValueError:
            errors.append('Invalid date format')

    return errors


def process_booking_submission(doctor, request_user, form_data, request):
    """Process comprehensive booking form submission and create appointment + Stripe session."""
    from src.services.appointment.models import Appointment, AppointmentTransaction, AppointmentServices

    try:
        print("Step 1: Validating booking data...")
        errors = validate_booking_data(form_data)
        if errors:
            print("Validation failed:", errors)
            return {'success': False, 'errors': errors}

        # Parse booking data
        print("Step 2: Parsing booking form data...")
        services_data = json.loads(form_data.get('selected_services', '[]'))
        appointment_type_display = form_data.get('selected_appointment_type', 'Clinic')

        # Patient info
        patient_first_name = form_data.get('first_name')
        patient_last_name = form_data.get('last_name')
        patient_email = form_data.get('email')
        patient_phone = form_data.get('phone_number')
        symptoms = form_data.get('symptoms', '')
        reason_for_visit = form_data.get('reason_for_visit', '')

        # Date/time parsing
        appointment_date = datetime.strptime(form_data.get('selected_date'), '%Y-%m-%d').date()
        appointment_time = datetime.strptime(form_data.get('selected_time'), '%H:%M').time()
        naive_dt = datetime.combine(appointment_date, appointment_time)
        appointment_datetime = timezone.make_aware(naive_dt, timezone.get_current_timezone())
        print(f"Appointment scheduled for {appointment_datetime}")

        # Duration (default 30 min unless doctor availability says otherwise)
        duration_minutes = 30
        availability = doctor.availability_set.filter(day_of_week=appointment_date.strftime('%A')).first()
        if availability:
            duration_minutes = availability.per_patient_time
        end_time_datetime = appointment_datetime + timedelta(minutes=duration_minutes)

        # Appointment type handling
        appointment_type_display_lower = appointment_type_display.lower()
        if appointment_type_display_lower == 'video call':
            appointment_type = 'video'
        elif appointment_type_display_lower == 'audio call':
            appointment_type = 'audio'
        else:
            appointment_type = 'clinic'
        print(f"Appointment type resolved as: {appointment_type}")

        # Description
        parts = []
        if symptoms:
            parts.append(f"Symptoms: {symptoms}")
        if reason_for_visit:
            parts.append(reason_for_visit)
        description = '. '.join(parts) if parts else "General consultation"

        # Total cost
        total_cost = calculate_booking_cost(doctor, services_data)
        print(f"Total cost computed: {total_cost}")

        with transaction.atomic():
            print("Step 3: Creating Appointment...")
            appointment = Appointment.objects.create(
                doctor=doctor,
                patient=request_user,
                appointment_type=appointment_type,
                appointment_date=appointment_datetime,
                start_time=appointment_time,
                end_time=end_time_datetime.time(),
                description=description[:50],
                status='pending'
            )
            print(f"Appointment {appointment.id} created")

            # Attach services
            print("Step 4: Attaching services...")
            service_ids = [s['id'] if isinstance(s, dict) else s for s in services_data if s]
            valid_services = DoctorServices.objects.filter(id__in=service_ids, doctor=doctor, is_active=True)
            for service_instance in valid_services:
                AppointmentServices.objects.create(
                    appointment=appointment,
                    service=service_instance,
                    is_active=True
                )
            print(f"Services attached: {[s.service_name for s in valid_services]}")

            # Create transaction
            txn_id = f"APPT-{appointment.id}-{int(appointment_datetime.timestamp())}"
            transaction_obj = AppointmentTransaction.objects.create(
                appointment=appointment,
                transaction_id=txn_id,
                amount=total_cost,
                payment_method=form_data.get('payment_method', 'card'),
                notes="",
                status='pending'
            )
            print(f"Transaction {txn_id} created")

            # Consultation record
            start_dt = datetime.combine(appointment.appointment_date.date(), appointment.start_time)
            end_dt = datetime.combine(appointment.appointment_date.date(), appointment.end_time)
            duration_minutes = int((end_dt - start_dt).total_seconds() / 60)
            consultation = None

            if appointment_type in ["clinic", "video", "audio"]:
                consultation = AppointmentConsultation.objects.create(
                    doctor=appointment.doctor,
                    consultation_date=appointment.appointment_date,
                    title=f"Consultation with {appointment.doctor.user.get_full_name()}",
                    duration_minutes=duration_minutes,
                    patient=request.user,
                    consultation_type=appointment.appointment_type,
                    notes=reason_for_visit,
                    payment_amount=total_cost,
                    status='pending',
                    platform_type='zoom',
                )
                print(f"Consultation {consultation.id} created")

            # Stripe checkout session
            print("Step 5: Creating Stripe checkout session...")
            try:
                session = stripe_appointment_checkout_create(
                    request=request,
                    doctor=doctor,
                    appointment=appointment,
                    total_cost=total_cost,
                    appointment_type_display=appointment_type_display,
                    patient_email=patient_email,
                    transaction_db_id=str(transaction_obj.id),
                    consultation=consultation
                )
                transaction_obj.notes = f"stripe_session_id={session.id}"
                transaction_obj.save(update_fields=['notes'])
                print(f"Stripe session created: {session.id}")
            except Exception as e:
                print("⚠️ Stripe checkout session failed:", str(e))
                raise

        return {
            'success': True,
            'session_url': session.url,
            'booking_details': {
                'appointment_id': appointment.id,
                'booking_number': f'DCRA{appointment.id}',
                'doctor': doctor.user.get_full_name(),
                'doctor_specialty': getattr(doctor, 'specialist', 'General Medicine') or 'General Medicine',
                'services': [s.service_name for s in valid_services],
                'appointment_type': appointment_type_display,
                'date': appointment_date.strftime('%Y-%m-%d'),
                'time': appointment_time.strftime('%H:%M'),
                'formatted_datetime': f"{appointment_time.strftime('%I:%M %p')}, {appointment_date.strftime('%d %b %Y')}",
                'patient_name': f"{patient_first_name} {patient_last_name}",
                'patient_email': patient_email,
                'patient_phone': patient_phone,
                'payment_method': form_data.get('payment_method', 'card'),
                'total_amount': float(total_cost),
                'status': 'pending'
            }
        }

    except Exception as e:
        print("❌ Booking failed with error:", str(e))
        return {'success': False, 'error': f'An error occurred while creating appointment: {str(e)}'}


def stripe_appointment_checkout_create(request, doctor, appointment, total_cost, appointment_type_display,
                                       patient_email, transaction_db_id, consultation):
    """Create a Stripe Checkout Session for the appointment."""
    currency = getattr(settings, 'DEFAULT_CURRENCY', 'usd')
    product_name = f"Appointment with Dr. {doctor.user.get_full_name()}"
    product_description = f"{appointment_type_display} on {appointment.appointment_date.strftime('%d %b %Y, %I:%M %p')}"

    success_url = request.build_absolute_uri(
        reverse('website:doctor_booking_success')
    ) + '?session_id={CHECKOUT_SESSION_ID}'
    cancel_url = request.build_absolute_uri(
        reverse('website:appointment_booking', kwargs={'doctor_id': doctor.id})
    )

    session = stripe.checkout.Session.create(
        mode='payment',
        customer_email=patient_email,
        line_items=[{
            'price_data': {
                'currency': currency,
                'product_data': {
                    'name': product_name,
                    'description': product_description,
                },
                'unit_amount': int(float(total_cost) * 100),
            },
            'quantity': 1,
        }],
        metadata={
            'appointment_id': str(appointment.id),
            'transaction_db_id': str(transaction_db_id),
            'patient_id': str(appointment.patient.id),
            "consultation_id": str(consultation.id) if consultation else "",
        },
        success_url=success_url,
        cancel_url=cancel_url,
    )
    return session


def get_specialty_services(specialty_id):
    """Get services for a specific specialty"""
    from src.services.doctor.models import DoctorSpeciality
    try:
        specialty = DoctorSpeciality.objects.get(id=specialty_id, is_available=True)
        services = specialty.services.filter(is_active=True)
        services_data = [{
            'id': s.id,
            'name': s.service_name,
            'price': float(s.price) if s.price else 0,
            'duration': s.duration_minutes,
            'description': s.description or '',
        } for s in services]
        return {'success': True, 'services': services_data, 'specialty_name': specialty.speciality}
    except DoctorSpeciality.DoesNotExist:
        return {'success': False, 'error': 'Specialty not found'}


def get_available_slots_for_date(doctor_id, selected_date):
    """Get available time slots for a specific date"""
    try:
        doctor = get_doctor_with_availability(doctor_id)
        if not doctor:
            return {'success': False, 'error': 'Doctor not found'}

        date_obj = datetime.strptime(selected_date, '%Y-%m-%d').date()
        day_data = get_doctor_availability(doctor, date_obj, 1).get(selected_date, {})

        return {
            'success': True,
            'date': selected_date,
            'available': day_data.get('available', False),
            'slots': day_data.get('slots', []),
            'reason': day_data.get('reason', '')
        }
    except ValueError:
        return {'success': False, 'error': 'Invalid date format'}
    except Exception as e:
        return {'success': False, 'error': f'An error occurred: {str(e)}'}
