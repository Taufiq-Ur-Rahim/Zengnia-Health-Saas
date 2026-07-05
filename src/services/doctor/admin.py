from django.contrib import admin
from .models import (
    Doctor, DoctorAvailability, DoctorHoliday, DoctorBreak,
    DoctorExperience, DoctorServices, DoctorSpeciality, DoctorAward,
    DoctorClinic, ClinicTiming
)


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ('user', 'organization', 'doctor_department', 'designation', 'specialist', 'is_active')
    list_filter = ('is_active', 'organization', 'doctor_department')
    search_fields = ('user__first_name', 'user__last_name', 'designation', 'specialist')
    readonly_fields = ('created_at', 'updated_at')


class DoctorAvailabilityInline(admin.TabularInline):
    model = DoctorAvailability
    extra = 1


class DoctorHolidayInline(admin.TabularInline):
    model = DoctorHoliday
    extra = 1


class DoctorBreakInline(admin.TabularInline):
    model = DoctorBreak
    extra = 1


class DoctorExperienceInline(admin.TabularInline):
    model = DoctorExperience
    extra = 1


class DoctorSpecialityInline(admin.TabularInline):
    model = DoctorSpeciality
    extra = 1


class DoctorAwardInline(admin.TabularInline):
    model = DoctorAward
    extra = 1


class ClinicTimingInline(admin.TabularInline):
    model = ClinicTiming
    extra = 1


@admin.register(DoctorClinic)
class DoctorClinicAdmin(admin.ModelAdmin):
    list_display = ('clinic_name', 'doctor', 'country', 'city', 'fee')
    search_fields = ('clinic_name', 'doctor__user__first_name', 'doctor__user__last_name', 'city')
    list_filter = ('country',)
    inlines = [ClinicTimingInline]
    readonly_fields = ('created_at', 'updated_at')


# Register inlines with DoctorAdmin for editing related models inline
DoctorAdmin.inlines = [
    DoctorAvailabilityInline,
    DoctorHolidayInline,
    DoctorBreakInline,
    DoctorExperienceInline,
    DoctorSpecialityInline,
    DoctorAwardInline,
]


# Optionally, register other models individually if you want separate admin views

@admin.register(DoctorAvailability)
class DoctorAvailabilityAdmin(admin.ModelAdmin):
    list_display = ('doctor', 'day_of_week', 'start_time', 'end_time')
    list_filter = ('day_of_week',)
    search_fields = ('doctor__user__first_name', 'doctor__user__last_name')


@admin.register(DoctorHoliday)
class DoctorHolidayAdmin(admin.ModelAdmin):
    list_display = ('doctor', 'date', 'reason')
    search_fields = ('doctor__user__first_name', 'doctor__user__last_name', 'reason')


@admin.register(DoctorBreak)
class DoctorBreakAdmin(admin.ModelAdmin):
    list_display = ('doctor', 'type', 'date', 'start_time', 'end_time')
    list_filter = ('type',)
    search_fields = ('doctor__user__first_name', 'doctor__user__last_name')


@admin.register(DoctorExperience)
class DoctorExperienceAdmin(admin.ModelAdmin):
    list_display = ('doctor', 'organization', 'designation', 'start_date', 'end_date')
    search_fields = ('doctor__user__first_name', 'doctor__user__last_name', 'organization', 'designation')


@admin.register(DoctorSpeciality)
class DoctorSpecialityAdmin(admin.ModelAdmin):
    list_display = ('doctor', 'speciality')
    search_fields = ('doctor__user__first_name', 'doctor__user__last_name', 'speciality')
    
    
@admin.register(DoctorServices)
class DoctorServiceAdmin(admin.ModelAdmin):
    list_display = ('doctor', 'speciality', 'service_name', 'price', 'duration_minutes', 'is_active')
    search_fields = ('doctor__user__first_name', 'doctor__user__last_name', 'service_name')
    list_filter = ('is_active', 'speciality')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(DoctorAward)
class DoctorAwardAdmin(admin.ModelAdmin):
    list_display = ('doctor', 'title', 'date_received')
    search_fields = ('doctor__user__first_name', 'doctor__user__last_name', 'title')


@admin.register(ClinicTiming)
class ClinicTimingAdmin(admin.ModelAdmin):
    list_display = ('clinic', 'day', 'start_time', 'end_time')
    list_filter = ('day',)
    search_fields = ('clinic__clinic_name',)
