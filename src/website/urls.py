from django.urls import path
from django.views.generic import TemplateView

from src.website.views import BookingPaymentSuccessView, GetAvailableSlotsView, GetSpecialtyServicesView, \
    HomeTemplateView, AboutTemplateView, ContactTemplateView, PricingTemplateView, \
    TeleMedicineTemplateView, TelePharmacyTemplateView, BillingTemplateView, DoctorListTemplateView, \
    DoctorDetailTemplateView, AppointmentBookingTemplateView, RequestDemoView

app_name = "website"
urlpatterns = [
    path('', HomeTemplateView.as_view(), name='home'),
    path('telemedicine-and-consultation/', TeleMedicineTemplateView.as_view(), name='telemedicine'),
    path('tele-pharmacy/', TelePharmacyTemplateView.as_view(), name='telepharmacy'),
    path('doctor-list/', DoctorListTemplateView.as_view(), name='doctor_list'),
    path('doctor-detail/<int:doctor_id>/', DoctorDetailTemplateView.as_view(), name='doctor_detail'),

    path('appointment-booking/<int:doctor_id>/', AppointmentBookingTemplateView.as_view(), name='appointment_booking'),

    path('specialty-services/', GetSpecialtyServicesView.as_view(), name='get_specialty_services'),
    path('get-doctor-available-slots/', GetAvailableSlotsView.as_view(), name='get_available_slots'),
    path('doctor/booking-site/success/', BookingPaymentSuccessView.as_view(), name='doctor_booking_success'),

    path('billing-and-insurance/', BillingTemplateView.as_view(), name='billing'),
    path('about/', AboutTemplateView.as_view(), name='about'),
    path('about/', AboutTemplateView.as_view(), name='about'),
    path('pricing/', PricingTemplateView.as_view(), name='pricing'),
    path('contact/', ContactTemplateView.as_view(), name='contact'),
    path("request-demo/", RequestDemoView.as_view(), name="request_demo"),
]

urlpatterns += [
    path('solutions/', TemplateView.as_view(template_name="website/solutions.html"), name="solutions"),
    path('industries/', TemplateView.as_view(template_name="website/industries.html"), name="industries"),
    path('all-in-one-suite/', TemplateView.as_view(template_name="website/all-in-one-suite.html"),
         name="all-in-one-suite"),
    path('tele-medicine/', TemplateView.as_view(template_name="website/telemedicine.html"), name="telemedicine"),
    path('tele-pharmacy/', TemplateView.as_view(template_name="website/telepharmacy.html"), name="telepharmacy"),
    path('medical-billing/', TemplateView.as_view(template_name="website/medical_billing.html"),
         name="medical_billing"),
    path('ehr/', TemplateView.as_view(template_name="website/ehr.html"), name="ehr"),
    path('emr/', TemplateView.as_view(template_name="website/emr.html"), name="emr"),
    path('why-zenara/', TemplateView.as_view(template_name="website/why-zenera.html"), name="why-zenara"),
    path('career/', TemplateView.as_view(template_name="website/career.html"), name="career"),
]
