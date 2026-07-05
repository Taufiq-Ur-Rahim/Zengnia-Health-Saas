from django.contrib import admin
from .models import Organization, Department, OrganizationMember


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'phone', 'city', 'state', 'country', 'is_active', 'is_completed', 'created_on')
    list_filter = ('is_active', 'is_completed', 'country', 'state')
    search_fields = ('name', 'email', 'city', 'state', 'tagline')
    readonly_fields = ('created_on', 'updated_on')
    ordering = ('-created_on',)
    fieldsets = (
        (None, {
            'fields': ('name', 'tagline', 'description', 'content')
        }),
        ('Contact Info', {
            'fields': ('phone', 'email', 'address', 'city', 'state', 'country')
        }),
        ('Status and Owner', {
            'fields': ('owned_by', 'is_active', 'is_completed')
        }),
        ('Admin Notes', {
            'fields': ('note',)
        }),
        ('Timestamps', {
            'fields': ('created_on', 'updated_on')
        }),
    )


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'created_at', 'updated_at')
    search_fields = ('name',)
    list_filter = ('created_at', 'updated_at')


@admin.register(OrganizationMember)
class OrganizationMemberAdmin(admin.ModelAdmin):
    list_display = ('organization', 'user', 'role')
