from django.contrib import admin

from .models import StripeCustomer, Price, Product, Refund, Subscription,PaymentMethod


@admin.register(StripeCustomer)
class StripeCustomerAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'user', 'customer_id',
    ]


@admin.register(Price)
class PriceAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'product', 'recurring_interval', 'recurring_usage_type', 'currency', 'type', 'active'
    ]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'name', 'description', 'default_price', 'active'
    ]
    search_fields = ['name']
    ordering = ['name']
    list_editable = ['active']
    readonly_fields = ['full_response']
    exclude = ['full_response']

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return ['full_response']


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'payment_intent_id', 'amount', 'reason', 'status', 'related_object', 'created_at', 'updated_at')
    list_filter = ('status', 'reason', 'created_at')
    search_fields = ('payment_intent_id', 'description')

    def related_object(self, obj):
        return f"{obj.content_type} - {obj.object_id}" if obj.related_object else "None"

    related_object.short_description = 'Related Object'


admin.site.register(Subscription)
admin.site.register(PaymentMethod)
