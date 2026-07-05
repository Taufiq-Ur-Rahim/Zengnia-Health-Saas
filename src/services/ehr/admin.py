from django.contrib import admin
from .models import (
    MedicalCode, Encounter, VitalSign, Prescription,
    Specialty, RecordType, MedicalRecord, MedicalRecordDocument,
    ProgressNote, CarePlan, Diagnosis, DiagnosisTest
)


@admin.register(MedicalCode)
class MedicalCodeAdmin(admin.ModelAdmin):
    list_display = ('code', 'code_type', 'effective_date', 'created_at')
    search_fields = ('code', 'description')
    list_filter = ('code_type',)


@admin.register(Encounter)
class EncounterAdmin(admin.ModelAdmin):
    list_display = ('patient', 'doctor', 'encounter_type', 'encounter_date')
    list_filter = ('encounter_type', 'encounter_date')
    search_fields = ('patient__email', 'doctor__user__email', 'reason_for_visit')


@admin.register(VitalSign)
class VitalSignAdmin(admin.ModelAdmin):
    list_display = ('encounter', 'temperature_c', 'heart_rate', 'recorded_at')
    list_filter = ('recorded_at',)
    search_fields = ('encounter__patient__email',)


@admin.register(Prescription)
class PrescriptionAdmin(admin.ModelAdmin):
    list_display = ('patient', 'doctor', 'medicine', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('patient__email', 'doctor__user__email', 'medicine')


@admin.register(Specialty)
class SpecialtyAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


@admin.register(RecordType)
class RecordTypeAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


@admin.register(MedicalRecord)
class MedicalRecordAdmin(admin.ModelAdmin):
    list_display = ('title', 'patient', 'record_type', 'specialty', 'date_performed')
    list_filter = ('record_type', 'specialty', 'date_performed')
    search_fields = ('patient__email', 'title')


@admin.register(MedicalRecordDocument)
class MedicalRecordDocumentAdmin(admin.ModelAdmin):
    list_display = ('record', 'uploaded_at', 'uploaded_by')
    search_fields = ('record__patient__email',)


@admin.register(ProgressNote)
class ProgressNoteAdmin(admin.ModelAdmin):
    list_display = ('patient', 'encounter', 'created_at')
    search_fields = ('patient__email', 'encounter__id')


@admin.register(CarePlan)
class CarePlanAdmin(admin.ModelAdmin):
    list_display = ('patient', 'encounter', 'created_at')
    search_fields = ('patient__email', 'encounter__id')


@admin.register(Diagnosis)
class DiagnosisAdmin(admin.ModelAdmin):
    list_display = ('encounter', 'diagnosis_code', 'created_at')
    search_fields = ('diagnosis_code__code',)
    list_filter = ('created_at',)


@admin.register(DiagnosisTest)
class DiagnosisTestAdmin(admin.ModelAdmin):
    list_display = ('encounter', 'age', 'height', 'weight')
    search_fields = ('encounter__patient__email',)
    list_filter = ('created_at',)
