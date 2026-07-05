from django.urls import path

from . import views
from .views import DiagnosisTestListView, DiagnosisListView, DiagnosisTestCreateView, \
    DiagnosisTestUpdateView, DiagnosisTestDeleteView, DiagnosisCreateView, DiagnosisUpdateView, DiagnosisDeleteView

app_name = "ehr"

urlpatterns = [
    # MedicalCode
    path("medical-code/", views.MedicalCodeListView.as_view(), name="medicalcode_list"),
    path("medical-code/create/", views.MedicalCodeCreateView.as_view(), name="medicalcode_create"),
    path("medical-code/<str:pk>/edit/", views.MedicalCodeUpdateView.as_view(), name="medicalcode_update"),
    path("medical-code/<str:pk>/delete/", views.MedicalCodeDeleteView.as_view(), name="medicalcode_delete"),

    # Encounter
    path("encounter/", views.EncounterListView.as_view(), name="encounter_list"),
    path("encounter/create/", views.EncounterCreateView.as_view(), name="encounter_create"),
    path("encounter/<str:pk>/detail/", views.EncounterDetailView.as_view(), name="encounter_detail"),
    path("encounter/<str:pk>/edit/", views.EncounterUpdateView.as_view(), name="encounter_update"),
    path("encounter/<str:pk>/delete/", views.EncounterDeleteView.as_view(), name="encounter_delete"),

    # VitalSign
    path("vitalsign/", views.VitalSignListView.as_view(), name="vitalsign_list"),
    path("vitalsign/create/", views.VitalSignCreateView.as_view(), name="vitalsign_create"),
    path("vitalsign/<str:pk>/edit/", views.VitalSignUpdateView.as_view(), name="vitalsign_update"),
    path("vitalsign/<str:pk>/delete/", views.VitalSignDeleteView.as_view(), name="vitalsign_delete"),

    # Prescription
    path("prescription/", views.PrescriptionListView.as_view(), name="prescription_list"),
    path("prescription/create/", views.PrescriptionCreateView.as_view(), name="prescription_create"),
    path("prescription/<str:pk>/edit/", views.PrescriptionUpdateView.as_view(), name="prescription_update"),
    path("prescription/<str:pk>/delete/", views.PrescriptionDeleteView.as_view(), name="prescription_delete"),

    # Specialty
    path("specialty/", views.SpecialtyListView.as_view(), name="specialty_list"),
    path("specialty/create/", views.SpecialtyCreateView.as_view(), name="specialty_create"),
    path("specialty/<str:pk>/edit/", views.SpecialtyUpdateView.as_view(), name="specialty_update"),
    path("specialty/<str:pk>/delete/", views.SpecialtyDeleteView.as_view(), name="specialty_delete"),

    # RecordType
    path("record-type/", views.RecordTypeListView.as_view(), name="recordtype_list"),
    path("record-type/create/", views.RecordTypeCreateView.as_view(), name="recordtype_create"),
    path("record-type/<str:pk>/edit/", views.RecordTypeUpdateView.as_view(), name="recordtype_update"),
    path("record-type/<str:pk>/delete/", views.RecordTypeDeleteView.as_view(), name="recordtype_delete"),

    # MedicalRecord
    path("medical-record/", views.MedicalRecordListView.as_view(), name="medicalrecord_list"),
    path("medical-record/create/", views.MedicalRecordCreateView.as_view(), name="medicalrecord_create"),
    path("medical-record/<str:pk>/edit/", views.MedicalRecordUpdateView.as_view(), name="medicalrecord_update"),
    path("medical-record/<str:pk>/delete/", views.MedicalRecordDeleteView.as_view(), name="medicalrecord_delete"),

    # MedicalRecordDocument
    path("medical-record-document/", views.MedicalRecordDocumentListView.as_view(), name="medicalrecorddocument_list"),
    path("medical-record-document/create/", views.MedicalRecordDocumentCreateView.as_view(),
         name="medicalrecorddocument_create"),
    path("medical-record-document/<str:pk>/edit/", views.MedicalRecordDocumentUpdateView.as_view(),
         name="medicalrecorddocument_update"),
    path("medical-record-document/<str:pk>/delete/", views.MedicalRecordDocumentDeleteView.as_view(),
         name="medicalrecorddocument_delete"),

    # ProgressNote
    path("progress-note/", views.ProgressNoteListView.as_view(), name="progressnote_list"),
    path("progress-note/create/", views.ProgressNoteCreateView.as_view(), name="progressnote_create"),
    path("progress-note/<str:pk>/edit/", views.ProgressNoteUpdateView.as_view(), name="progressnote_update"),
    path("progress-note/<str:pk>/delete/", views.ProgressNoteDeleteView.as_view(), name="progressnote_delete"),

    # CarePlan
    path("careplan/", views.CarePlanListView.as_view(), name="careplan_list"),
    path("careplan/create/", views.CarePlanCreateView.as_view(), name="careplan_create"),
    path("careplan/<str:pk>/edit/", views.CarePlanUpdateView.as_view(), name="careplan_update"),
    path("careplan/<str:pk>/delete/", views.CarePlanDeleteView.as_view(), name="careplan_delete"),
]

urlpatterns += [
    path('diagnosis-test/', DiagnosisTestListView.as_view(), name="diagnosistest_list"),
    path('diagnosis-test/create/', DiagnosisTestCreateView.as_view(), name="diagnosistest_create"),
    path('diagnosis-test/<str:pk>/edit/', DiagnosisTestUpdateView.as_view(), name="diagnosistest_update"),
    path('diagnosis-test/<str:pk>/delete/', DiagnosisTestDeleteView.as_view(), name="diagnosistest_delete"),

    path('diagnosis/', DiagnosisListView.as_view(), name="diagnosis_list"),
    path('diagnosis/create/', DiagnosisCreateView.as_view(), name="diagnosis_create"),
    path('diagnosis/<str:pk>/edit/', DiagnosisUpdateView.as_view(), name="diagnosis_update"),
    path('diagnosis/<str:pk>/delete/', DiagnosisDeleteView.as_view(), name="diagnosis_delete")
]
