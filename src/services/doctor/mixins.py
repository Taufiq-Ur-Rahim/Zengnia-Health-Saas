from django.http import JsonResponse
from src.core.mixins import CustomListViewMixin, CustomDetailViewMixin, CustomCreateViewMixin, CustomUpdateViewMixin, \
    CustomDeleteViewMixin
from .bll import get_available_slots_for_date, get_doctor_with_availability, get_specialty_services, \
    prepare_booking_context, process_booking_submission


class GenericListViewMixin(CustomListViewMixin):
    permission_prefix = 'doctor'
    subscription_type = 'telemedicine'


class GenericDetailViewMixin(CustomDetailViewMixin):
    permission_prefix = 'doctor'
    subscription_type = 'telemedicine'


class GenericCreateViewMixin(CustomCreateViewMixin):
    permission_prefix = 'doctor'
    subscription_type = 'telemedicine'


class GenericUpdateViewMixin(CustomUpdateViewMixin):
    permission_prefix = 'doctor'
    subscription_type = 'telemedicine'


class GenericDeleteViewMixin(CustomDeleteViewMixin):
    permission_prefix = 'doctor'
    subscription_type = 'telemedicine'


class BookingContextMixin:
    """Mixin for booking-related context"""

    def get_booking_context(self, doctor_id):
        """Get context data for booking"""
        doctor = get_doctor_with_availability(doctor_id)
        return prepare_booking_context(doctor)


class BookingFormMixin:
    """Mixin for handling booking form submissions"""

    def handle_booking_submission(self, request, doctor_id):
        """Handle booking form submission"""
        doctor = get_doctor_with_availability(doctor_id)
        if not doctor:
            return JsonResponse({
                'success': False,
                'error': 'Doctor not found'
            })

        # Pass request so BLL can construct Stripe URLs
        result = process_booking_submission(doctor, request.user, request.POST, request)
        return JsonResponse(result)


class BookingAjaxMixin:
    """Mixin for booking AJAX endpoints"""

    def get_specialty_services_response(self, specialty_id):
        """Get services for a specialty"""
        result = get_specialty_services(specialty_id)
        return JsonResponse(result)

    def get_available_slots_response(self, doctor_id, selected_date):
        """Get available slots for a date"""
        result = get_available_slots_for_date(doctor_id, selected_date)
        return JsonResponse(result)
