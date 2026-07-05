from django.contrib import admin

from django.contrib import admin
from .models import (
    InsuranceProvider, InsurancePlan, PatientInsurance,
    Invoice, InvoiceItem, ClaimRequest, InsuranceClaim,
    Payment, Refund
)


# -------------------
# Insurance
# -------------------
class InsurancePlanInline(admin.TabularInline):
    model = InsurancePlan
    extra = 1
    fields = (
        "name", "plan_type", "co_pay_percentage", "co_pay_fixed", "coverage_limit", "deductible", "out_of_pocket_max",
        "is_active")
    show_change_link = True


@admin.register(InsuranceProvider)
class InsuranceProviderAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "payer_id", "contact_email", "contact_phone", "is_active")
    search_fields = ("name", "code", "payer_id", "contact_email")
    list_filter = ("is_active",)
    ordering = ("name",)
    inlines = [InsurancePlanInline]


@admin.register(InsurancePlan)
class InsurancePlanAdmin(admin.ModelAdmin):
    list_display = ("name", "provider", "plan_type", "co_pay_percentage", "co_pay_fixed", "coverage_limit", "is_active")
    search_fields = ("name", "provider__name")
    list_filter = ("plan_type", "is_active", "provider")


@admin.register(PatientInsurance)
class PatientInsuranceAdmin(admin.ModelAdmin):
    list_display = (
        "patient", "plan", "policy_number", "relationship", "is_primary", "is_active", "valid_from", "valid_until")
    search_fields = ("policy_number", "patient__username", "plan__name")
    list_filter = ("is_primary", "is_active", "relationship", "plan__provider")


class InvoiceItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 1


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = (
        "invoice_number", "patient", "date_issued", "due_date", "status", "service_type", "total_amount")
    search_fields = ("invoice_number", "patient__username")
    list_filter = ("status", "service_type", "date_issued")
    inlines = [InvoiceItemInline]


@admin.register(ClaimRequest)
class ClaimRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "patient", "invoice", "insurance", "status", "approved_by", "approved_date")
    search_fields = ("patient__username", "invoice__invoice_number")
    list_filter = ("status", "created_at")


@admin.register(InsuranceClaim)
class InsuranceClaimAdmin(admin.ModelAdmin):
    list_display = (
        "claim_number", "invoice", "patient_insurance", "status", "amount_claimed", "amount_paid", "submitted_date")
    search_fields = ("claim_number", "invoice__invoice_number")
    list_filter = ("status", "submitted_date", "processed_date")


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("invoice", "amount", "payment_date", "payment_method", "payment_source", "transaction_id")
    search_fields = ("invoice__invoice_number", "transaction_id")
    list_filter = ("payment_method", "payment_source", "payment_date")


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = ("invoice", "amount", "status", "payment_method", "payment_date")
    search_fields = ("invoice__invoice_number",)
    list_filter = ("status", "payment_method")
