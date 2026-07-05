from django.urls import path

from src.services.consultations.views import ZoomConfigSetupView, PharmacistConsultationListView, \
    AppointmentConsultationListView, PharmacistConsultationDetailView, AppointmentConsultationUpdateView, \
    PharmacistConsultationUpdateView
from src.services.consultations.views import (
    PharmacistConsultationNoteListView, PharmacistConsultationNoteCreateView, AppointmentConsultationNoteCreateView,
    AppointmentConsultationNoteDeleteView, AppointmentConsultationNoteUpdateView, PharmacistConsultationNoteDeleteView,
    PharmacistConsultationNoteUpdateView, AppointmentConsultationNoteListView
)

app_name = "consultations"

urlpatterns = [
    path('zoom-config/setup/', ZoomConfigSetupView.as_view(), name='zoom_config_setup'),
]

urlpatterns += [
    path('appointment-consultation/', AppointmentConsultationListView.as_view(), name='appointmentconsultation_list'),
    path('appointment-consultation/<str:pk>/detail/', AppointmentConsultationListView.as_view(),
         name='appointmentconsultation_modal_detail'),
    path('appointment-consultation/<str:pk>/update/', AppointmentConsultationUpdateView.as_view(),
         name='appointmentconsultation_update'),
    path('pharmacist-consultation/', PharmacistConsultationListView.as_view(), name='pharmacistconsultation_list'),
    path('pharmacist-consultation/<str:pk>/detail/', PharmacistConsultationDetailView.as_view(),
         name='pharmacistconsultation_modal_detail'),
    path('pharmacist-consultation/<str:pk>/update/', PharmacistConsultationUpdateView.as_view(),
         name='pharmacistconsultation_update'),

]

# urlpatterns += [
#     path('pharmacist-consultation-notes/', PharmacistConsultationNoteListView.as_view(),
#          name='pharmacistconsultationnote_list'),
#     path('pharmacist-consultation-note/create/', PharmacistConsultationNoteCreateView.as_view(),
#          name='pharmacistconsultationnote_create'),
#     path('pharmacist-consultation-note/<str:pk>/update/', PharmacistConsultationNoteUpdateView.as_view(),
#          name='pharmacistconsultationnote_update'),
#     path('pharmacist-consultation-note//<str:pk>/delete/', PharmacistConsultationNoteDeleteView.as_view(),
#          name='pharmacistconsultationnote_delete'),
# ]

# urlpatterns += [
#     path('appointment-consultation-notes/', AppointmentConsultationNoteListView.as_view(),
#          name='appointmentconsultationnote_list'),
#     path('appointment-consultation-note/create/', AppointmentConsultationNoteCreateView.as_view(),
#          name='appointmentconsultationnote_create'),
#     path('appointment-consultation-note/<str:pk>/update/', AppointmentConsultationNoteUpdateView.as_view(),
#          name='appointmentconsultationnote_update'),
#     path('appointment-consultation-note//<str:pk>/delete/', AppointmentConsultationNoteDeleteView.as_view(),
#          name='appointmentconsultationnote_delete'),
# ]
