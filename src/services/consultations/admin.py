from django.contrib import admin
from .models import (
    ZoomConfig,
    PharmacistConsultation,
    PharmacistConsultationNote,
    AppointmentConsultation,
    AppointmentConsultationNote
)


# ---------------- ZoomConfig Admin ----------------
@admin.register(ZoomConfig)
class ZoomConfigAdmin(admin.ModelAdmin):
    list_display = ('user', 'zoom_client_id', 'zoom_account_id', 'is_active', 'token_last_fetched', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('user__username', 'zoom_client_id', 'zoom_account_id')
    readonly_fields = ('access_token', 'token_last_fetched', 'created_at', 'updated_at')
    fieldsets = (
        (None, {
            'fields': ('user', 'zoom_client_id', 'zoom_client_secret', 'zoom_account_id', 'is_active')
        }),
        ('Token Info', {
            'fields': ('access_token', 'token_last_fetched')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )


# ---------------- PharmacistConsultation Note Inline ----------------
class PharmacistConsultationNoteInline(admin.TabularInline):
    model = PharmacistConsultationNote
    extra = 0
    readonly_fields = ('created_by', 'created_at')
    can_delete = True


# ---------------- PharmacistConsultation Admin ----------------
@admin.register(PharmacistConsultation)
class PharmacistConsultationAdmin(admin.ModelAdmin):
    list_display = ('title', 'consultation_type', 'pharmacist', 'patient', 'consultation_date', 'status')
    list_filter = ('status', 'consultation_type', 'platform_type')
    search_fields = ('title', 'pharmacist__username', 'patient__username', 'order__order_number')
    readonly_fields = ('meeting_id', 'join_url', 'start_url', 'created_at')
    inlines = [PharmacistConsultationNoteInline]


# ---------------- PharmacistConsultationNote Admin ----------------
@admin.register(PharmacistConsultationNote)
class PharmacistConsultationNoteAdmin(admin.ModelAdmin):
    list_display = ('consultation', 'created_by', 'created_at')
    search_fields = ('consultation__title', 'created_by__username', 'note')
    readonly_fields = ('created_at',)


# ---------------- AppointmentConsultation Note Inline ----------------
class AppointmentConsultationNoteInline(admin.TabularInline):
    model = AppointmentConsultationNote
    extra = 0
    readonly_fields = ('created_by', 'created_at')
    can_delete = True


# ---------------- AppointmentConsultation Admin ----------------
@admin.register(AppointmentConsultation)
class AppointmentConsultationAdmin(admin.ModelAdmin):
    list_display = ('title', 'consultation_type', 'doctor', 'patient', 'consultation_date', 'status')
    list_filter = ('status', 'platform_type')
    search_fields = ('title', 'doctor__username', 'patient__username')
    readonly_fields = ('meeting_id', 'join_url', 'start_url', 'created_at')
    inlines = [AppointmentConsultationNoteInline]


# ---------------- AppointmentConsultationNote Admin ----------------
@admin.register(AppointmentConsultationNote)
class AppointmentConsultationNoteAdmin(admin.ModelAdmin):
    list_display = ('consultation', 'created_by', 'created_at')
    search_fields = ('consultation__title', 'created_by__username', 'note')
    readonly_fields = ('created_at',)
