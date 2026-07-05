from django.contrib import admin
from src.services.appointment.models import Appointment, AppointmentTransaction, AppointmentServices, ConsentForm


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        'doctor', 'patient', 'appointment_date', 'status', 'is_active', 'created_at', 'updated_at')
    list_filter = ('status', 'doctor', 'appointment_date', 'is_active')
    search_fields = ('doctor__user__username', 'patient__username', 'description')
    date_hierarchy = 'appointment_date'
    ordering = ('-appointment_date',)
    readonly_fields = ('created_at', 'updated_at')


@admin.register(AppointmentServices)
class AppointmentServicesAdmin(admin.ModelAdmin):
    list_display = (
        'appointment', 'service', 'is_active', 'created_at', 'updated_at')
    list_filter = ('is_active', 'appointment__doctor', 'service')
    search_fields = ('appointment__patient__username', 'service__name')
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')


@admin.register(AppointmentTransaction)
class AppointmentTransactionAdmin(admin.ModelAdmin):
    list_display = (
        'appointment', 'transaction_id', 'amount', 'payment_method', 'status', 'payment_date', 'created_at',
        'updated_at')
    list_filter = ('payment_method', 'status', 'appointment__doctor', 'payment_date')
    search_fields = ('transaction_id', 'appointment__patient__username', 'notes')
    date_hierarchy = 'payment_date'
    ordering = ('-payment_date',)
    readonly_fields = ('payment_date', 'created_at', 'updated_at')


@admin.register(ConsentForm)
class ConsentFormAdmin(admin.ModelAdmin):
    list_display = (
    'patient', 'consent_type', 'appointment', 'is_consented', 'consent_date', 'expiry_date', 'is_active', 'created_at',
    'updated_at')
    list_filter = ('consent_type', 'is_consented', 'is_active')
    search_fields = ('patient__username', 'consent_type', 'details')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')  # Read-only fields to prevent accidental editing
