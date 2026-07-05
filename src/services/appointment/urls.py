from django.urls import path
from src.services.appointment.views import (
    AppointmentListView, AppointmentUpdateView, AppointmentCreateView, AppointmentDeleteView, AppointmentDetailView
)

app_name = 'appointment'

# -------------------------
# Appointment Views
# -------------------------
urlpatterns = [
    path('appointment/', AppointmentListView.as_view(), name='appointment_list'),
    path('appointment/create/', AppointmentCreateView.as_view(), name='appointment_create'),
    path('appointment/detail/<str:pk>/', AppointmentDetailView.as_view(), name='appointment_detail'),
    path('appointment/update/<str:pk>/', AppointmentUpdateView.as_view(), name='appointment_update'),
    path('appointment/delete/<str:pk>/', AppointmentDeleteView.as_view(), name='appointment_delete'),
]
