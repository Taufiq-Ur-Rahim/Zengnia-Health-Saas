from django.contrib import admin
from .models import (
    DrugCategory, DrugInventory,
    PrescriptionRequest, PrescriptionRequestItem,
    PrescriptionOrder, PrescriptionOrderItem,
    PrescriptionRefillRequest, RefillRequestItem, RefillOrderLink,
    BillingTransaction, PrescriptionShipment, PharmacyTiming, Pharmacy, PharmacyTiming,
    Pharmacist, PharmacistAvailability, PharmacistTimeSlot,
    PharmacistBreak, PharmacistHoliday
)


# ----------------------------
# Inline Admins
# ----------------------------
class PharmacyTimingInline(admin.TabularInline):
    model = PharmacyTiming
    extra = 7  # one per day of week


class PharmacistAvailabilityInline(admin.TabularInline):
    model = PharmacistAvailability
    extra = 7  # one per day of week


class PharmacistBreakInline(admin.TabularInline):
    model = PharmacistBreak
    extra = 1


class PharmacistHolidayInline(admin.TabularInline):
    model = PharmacistHoliday
    extra = 1


class PharmacistTimeSlotInline(admin.TabularInline):
    model = PharmacistTimeSlot
    extra = 0
    readonly_fields = ("start_datetime", "end_datetime", "status", "is_active")
    can_delete = False


# ----------------------------
# Main Admins
# ----------------------------
@admin.register(Pharmacy)
class PharmacyAdmin(admin.ModelAdmin):
    list_display = ("name", "license_number", "pharmacy_type", "phone", "is_active", "is_completed")
    list_filter = ("pharmacy_type", "is_active", "is_completed", "timezone")
    search_fields = ("name", "license_number", "user__username", "user__email")
    inlines = [PharmacyTimingInline]


@admin.register(Pharmacist)
class PharmacistAdmin(admin.ModelAdmin):
    list_display = ("get_name", "pharmacy", "license_number", "is_active", "appointment_duration", "buffer_time")
    list_filter = ("is_active", "pharmacy")
    search_fields = ("user__first_name", "user__last_name", "user__email", "license_number")
    inlines = [PharmacistAvailabilityInline, PharmacistBreakInline, PharmacistHolidayInline, PharmacistTimeSlotInline]

    def get_name(self, obj):
        return obj.user.get_full_name()

    get_name.short_description = "Pharmacist Name"


@admin.register(PharmacyTiming)
class PharmacyTimingAdmin(admin.ModelAdmin):
    list_display = ("pharmacy", "day_of_week", "open_time", "close_time", "is_closed")
    list_filter = ("pharmacy", "day_of_week", "is_closed")
    search_fields = ("pharmacy__name",)


@admin.register(PharmacistAvailability)
class PharmacistAvailabilityAdmin(admin.ModelAdmin):
    list_display = ("pharmacist", "day_of_week", "start_time", "end_time", "is_available")
    list_filter = ("pharmacist", "day_of_week", "is_available")
    search_fields = ("pharmacist__user__first_name", "pharmacist__user__last_name")


@admin.register(PharmacistTimeSlot)
class PharmacistTimeSlotAdmin(admin.ModelAdmin):
    list_display = ("pharmacist", "start_datetime", "end_datetime", "status", "is_active")
    list_filter = ("status", "is_active", "pharmacist")
    search_fields = ("pharmacist__user__first_name", "pharmacist__user__last_name")


@admin.register(PharmacistBreak)
class PharmacistBreakAdmin(admin.ModelAdmin):
    list_display = ("pharmacist", "start_time", "end_time", "description")
    list_filter = ("pharmacist",)
    search_fields = ("pharmacist__user__first_name", "pharmacist__user__last_name", "description")


@admin.register(PharmacistHoliday)
class PharmacistHolidayAdmin(admin.ModelAdmin):
    list_display = ("pharmacist", "start_date", "end_date", "reason")
    list_filter = ("pharmacist",)
    search_fields = ("pharmacist__user__first_name", "pharmacist__user__last_name", "reason")


@admin.register(DrugCategory)
class DrugCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "pharmacy", "parent_category", "is_active", "created_at")
    list_filter = ("is_active", "pharmacy")
    search_fields = ("name", "description")
    readonly_fields = ("created_at", "updated_at")


@admin.register(DrugInventory)
class DrugInventoryAdmin(admin.ModelAdmin):
    list_display = ("drug_name", "pharmacy", "category", "current_stock", "reorder_level",
                    "cost_per_unit", "selling_price", "expiry_date", "is_active", "is_low_stock")
    list_filter = ("is_active", "storage_condition", "pharmacy", "category")
    search_fields = ("drug_name", "manufacturer", "supplier", "bar_code", "lot_number")
    readonly_fields = ("created_at", "last_updated")
    date_hierarchy = "expiry_date"


class PrescriptionRequestItemInline(admin.TabularInline):
    model = PrescriptionRequestItem
    extra = 1


@admin.register(PrescriptionRequest)
class PrescriptionRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "pharmacy", "status", "priority",
                    "reviewed_by", "reviewed_at", "created_at", "updated_at")
    list_filter = ("status", "priority", "pharmacy")
    search_fields = ("id", "pharmacy__name")
    readonly_fields = ("created_at", "updated_at")
    inlines = [PrescriptionRequestItemInline]


@admin.register(PrescriptionRequestItem)
class PrescriptionRequestItemAdmin(admin.ModelAdmin):
    list_display = ("request", "prescription", "status", "priority", "reviewed_by", "reviewed_at")
    list_filter = ("status", "priority")
    search_fields = ("prescription__id", "request__id")


class PrescriptionOrderItemInline(admin.TabularInline):
    model = PrescriptionOrderItem
    extra = 1


@admin.register(PrescriptionOrder)
class PrescriptionOrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "pharmacy", "status", "priority",
                    "payment_status", "subtotal", "total_amount",
                    "created_at", "dispensed_at", "completed_at")
    list_filter = ("status", "priority", "payment_status", "pharmacy")
    search_fields = ("order_number", "pharmacy__name")
    readonly_fields = ("order_number", "created_at", "updated_at")
    inlines = [PrescriptionOrderItemInline]


@admin.register(PrescriptionOrderItem)
class PrescriptionOrderItemAdmin(admin.ModelAdmin):
    list_display = ("order", "drug", "quantity", "unit_price",
                    "total_price", "status", "verified_by", "verified_at")
    list_filter = ("status",)
    search_fields = ("drug__drug_name", "order__order_number")
    readonly_fields = ("created_at", "updated_at")


class RefillRequestItemInline(admin.TabularInline):
    model = RefillRequestItem
    extra = 1


@admin.register(PrescriptionRefillRequest)
class PrescriptionRefillRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "pharmacy", "status", "request_type",
                    "requested_refill_count", "approved_refill_count",
                    "remaining_refills", "created_at", "processed_at")
    list_filter = ("status", "request_type", "pharmacy")
    search_fields = ("order__order_number", "requested_by__username")
    readonly_fields = ("created_at", "updated_at")
    inlines = [RefillRequestItemInline]


@admin.register(RefillRequestItem)
class RefillRequestItemAdmin(admin.ModelAdmin):
    list_display = ("refill_request", "order_item", "quantity", "created_at")
    search_fields = ("order_item__drug__drug_name", "refill_request__id")


@admin.register(RefillOrderLink)
class RefillOrderLinkAdmin(admin.ModelAdmin):
    list_display = ("refill_request", "refill_order", "refill_number", "created_at")
    search_fields = ("refill_order__order_number", "refill_request__id")


@admin.register(BillingTransaction)
class BillingTransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "amount", "insurance_amount", "patient_amount",
                    "payment_method", "status", "transaction_id", "created_at")
    list_filter = ("status", "payment_method")
    search_fields = ("transaction_id", "order__order_number")
    readonly_fields = ("created_at", "processed_at")


@admin.register(PrescriptionShipment)
class PrescriptionShipmentAdmin(admin.ModelAdmin):
    list_display = ("order", "provider", "shipping_method", "shipment_status",
                    "tracking_id", "estimated_delivery", "reached_at", "created_at")
    list_filter = ("shipping_method", "shipment_status")
    search_fields = ("tracking_id", "order__order_number", "provider")
    readonly_fields = ("created_at", "updated_at")
