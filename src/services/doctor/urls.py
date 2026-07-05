from django.urls import path

from src.services.doctor.models import DoctorAward
from src.services.doctor.views import (
    BookingPaymentSuccessView, DoctorBookingPortalView, DoctorListView, DoctorCreateView, DoctorDetailView,
    DoctorAvailabilityCreateView,
    DoctorBreakCreateView,
    DoctorHolidayCreateView,
    DoctorExperienceCreateView,
    DoctorSpecialityCreateView,
    DoctorServicesCreateView,
    DoctorAwardCreateView,
    DoctorClinicCreateView,
    ClinicTimingCreateView, DoctorAvailabilityDeleteView, DoctorAwardDeleteView, DoctorUpdateView)

app_name = 'doctor'
urlpatterns = [
    path('doctor/', DoctorListView.as_view(), name='doctor_list'),
    path('doctor/create/', DoctorCreateView.as_view(), name='doctor_create'),
    path('doctor/<str:pk>/detail/', DoctorDetailView.as_view(), name='doctor_detail'),
    path('doctor/<str:pk>/booking/', DoctorBookingPortalView.as_view(), name='doctor_booking'),
    path('doctor/booking/success/', BookingPaymentSuccessView.as_view(template_name='doctor/booking_success.html'),
         name='doctor_booking_success'),
    path('doctor/<str:pk>/update/', DoctorUpdateView.as_view(), name='doctor_update'),
    path('doctor/<str:doctor_pk>/availability/create/', DoctorAvailabilityCreateView.as_view(),
         name='doctoravailability_create'),
    path('doctor/availability/<str:pk>/delete/', DoctorAvailabilityDeleteView.as_view(),
         name='doctoravailability_delete'),
    path('doctor/<str:doctor_pk>/break/create/', DoctorBreakCreateView.as_view(), name='doctorbreak_create'),
    path('doctor/<str:doctor_pk>/holiday/create/', DoctorHolidayCreateView.as_view(), name='doctorholiday_create'),
    path('doctor/<str:doctor_pk>/experience/create/', DoctorExperienceCreateView.as_view(),
         name='doctorexperience_create'),
    path('doctor/<str:doctor_pk>/speciality/create/', DoctorSpecialityCreateView.as_view(),
         name='doctorspeciality_create'),
    path('doctor/<str:doctor_pk>/service/create/', DoctorServicesCreateView.as_view(), name='doctorservice_create'),
    path('doctor/<str:doctor_pk>/award/create/', DoctorAwardCreateView.as_view(), name='doctoraward_create'),

    path('doctor/award/<str:pk>/delete/', DoctorAwardDeleteView.as_view(),
         name='doctoraward_delete'),
    path('doctor/<str:doctor_pk>/clinic/create/', DoctorClinicCreateView.as_view(), name='doctorclinic_create'),
    path('clinic/<str:clinic_id>/timing/create/', ClinicTimingCreateView.as_view(), name='clinic_timing_create'),
]
