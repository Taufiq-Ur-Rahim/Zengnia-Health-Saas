from datetime import timezone

from django.contrib import admin
from .models import DigitalSignatureProfile, SignatureAuditLog


@admin.register(DigitalSignatureProfile)
class DigitalSignatureProfileAdmin(admin.ModelAdmin):
    list_display = ['prescriber', 'certificate_serial', 'is_active', 'valid_until']
    list_filter = ['is_active', 'certificate_authority']
    actions = ['generate_keys', 'revoke_certificate']

    def generate_keys(self, request, queryset):
        for profile in queryset:
            if not profile.public_key:
                profile.generate_key_pair()
                profile.save()
                self.message_user(request, f"Keys generated for {profile.prescriber}")

    generate_keys.short_description = "Generate key pairs for selected profiles"

    def revoke_certificate(self, request, queryset):
        for profile in queryset:
            profile.is_active = False
            profile.revoked_at = timezone.now()
            profile.revocation_reason = "Revoked by admin"
            profile.save()
            self.message_user(request, f"Certificate revoked for {profile.prescriber}")

    revoke_certificate.short_description = "Revoke selected certificates"


@admin.register(SignatureAuditLog)
class SignatureAuditLogAdmin(admin.ModelAdmin):
    list_display = ['signature_profile', 'action', 'document_type', 'timestamp']
    list_filter = ['action', 'document_type', 'timestamp']
    readonly_fields = ['signature_profile', 'action', 'document_type', 'document_id',
                       'ip_address', 'user_agent', 'timestamp', 'details']
