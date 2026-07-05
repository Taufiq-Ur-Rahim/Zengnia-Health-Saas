import django_filters
from django import forms
from .models import (
    DrugCategory, DrugInventory, PrescriptionRequest,
    BillingTransaction, PrescriptionShipment,
    PrescriptionRefillRequest, PrescriptionOrder, Pharmacist, Pharmacy,
)


class PharmacyFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'placeholder': 'Search by name'})
    )
    address = django_filters.CharFilter(
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'placeholder': 'Search by address'})
    )
    pharmacy_type = django_filters.ChoiceFilter(
        choices=Pharmacy.PHARMACY_TYPES,
        widget=forms.Select(attrs={'placeholder': 'Select pharmacy type'})
    )

    class Meta:
        model = Pharmacy
        fields = ['name', 'address', 'pharmacy_type']


class PharmacistFilter(django_filters.FilterSet):
    user__username = django_filters.CharFilter(
        lookup_expr="icontains",
        widget=forms.TextInput(attrs={"placeholder": "Search by category name"})
    )

    class Meta:
        model = Pharmacist
        fields = ["user__username"]


class DrugCategoryFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(
        lookup_expr="icontains",
        widget=forms.TextInput(attrs={"placeholder": "Search by category name"})
    )

    class Meta:
        model = DrugCategory
        fields = ["name"]


class DrugInventoryFilter(django_filters.FilterSet):
    drug_name = django_filters.CharFilter(
        lookup_expr="icontains",
        widget=forms.TextInput(attrs={"placeholder": "Search by drug name"})
    )
    manufacturer = django_filters.CharFilter(
        lookup_expr="icontains",
        widget=forms.TextInput(attrs={"placeholder": "Search by manufacturer"})
    )
    supplier = django_filters.CharFilter(
        lookup_expr="icontains",
        widget=forms.TextInput(attrs={"placeholder": "Search by supplier"})
    )
    bar_code = django_filters.CharFilter(
        lookup_expr="icontains",
        widget=forms.TextInput(attrs={"placeholder": "Search by barcode"})
    )

    class Meta:
        model = DrugInventory
        fields = ["drug_name", "manufacturer", "supplier", "bar_code"]


class PrescriptionRequestFilter(django_filters.FilterSet):
    status = django_filters.ChoiceFilter(
        choices=PrescriptionRequest.STATUS_CHOICES,
        empty_label="Select status"
    )
    priority = django_filters.ChoiceFilter(
        choices=PrescriptionRequest.PRIORITY_CHOICES,
        empty_label="Select priority"
    )

    class Meta:
        model = PrescriptionRequest
        fields = ["status", "priority"]


class PrescriptionOrderFilter(django_filters.FilterSet):
    order_number = django_filters.CharFilter(
        lookup_expr="icontains",
        widget=forms.TextInput(attrs={"placeholder": "Search by order number"})
    )
    order_type = django_filters.ChoiceFilter(
        choices=PrescriptionOrder.ORDER_TYPE,
        empty_label="Select order type"
    )
    status = django_filters.ChoiceFilter(
        choices=PrescriptionOrder.ORDER_STATUS,
        empty_label="Select order status"
    )
    request_type = django_filters.ChoiceFilter(
        choices=PrescriptionOrder.REQUEST_TYPE,
        empty_label="Select request type"
    )
    payment_status = django_filters.ChoiceFilter(
        choices=PrescriptionOrder.PAYMENT_STATUS,
        empty_label="Select payment status"
    )

    class Meta:
        model = PrescriptionOrder
        fields = ["order_number", "order_type", "status", "priority", "request_type", "payment_status"]


class PrescriptionRefillRequestFilter(django_filters.FilterSet):
    request_type = django_filters.ChoiceFilter(
        choices=PrescriptionRefillRequest.REQUEST_TYPE,
        empty_label="Select request type"
    )
    status = django_filters.ChoiceFilter(
        choices=PrescriptionRefillRequest.STATUS_CHOICES,
        empty_label="Select request status"
    )

    class Meta:
        model = PrescriptionRefillRequest
        fields = ["request_type", "status"]


class BillingTransactionFilter(django_filters.FilterSet):
    payment_method = django_filters.ChoiceFilter(
        choices=BillingTransaction.PAYMENT_METHODS,
        empty_label="Select payment method"
    )
    status = django_filters.ChoiceFilter(
        choices=BillingTransaction.STATUS_CHOICES,
        empty_label="Select billing status"
    )
    transaction_id = django_filters.CharFilter(
        lookup_expr="icontains",
        widget=forms.TextInput(attrs={"placeholder": "Search by transaction ID"})
    )
    notes = django_filters.CharFilter(
        lookup_expr="icontains",
        widget=forms.TextInput(attrs={"placeholder": "Search by notes"})
    )

    class Meta:
        model = BillingTransaction
        fields = ["payment_method", "status", "transaction_id", "notes"]


class PrescriptionShipmentFilter(django_filters.FilterSet):
    shipping_method = django_filters.ChoiceFilter(
        choices=PrescriptionShipment.SHIPPING_METHODS,
        empty_label="Select shipping method"
    )
    shipment_status = django_filters.ChoiceFilter(
        choices=PrescriptionShipment.SHIPMENT_STATUS_CHOICE,
        empty_label="Select shipment status"
    )
    provider = django_filters.CharFilter(
        lookup_expr="icontains",
        widget=forms.TextInput(attrs={"placeholder": "Search by provider"})
    )
    tracking_id = django_filters.CharFilter(
        lookup_expr="icontains",
        widget=forms.TextInput(attrs={"placeholder": "Search by tracking ID"})
    )
    tracking_url = django_filters.CharFilter(
        lookup_expr="icontains",
        widget=forms.TextInput(attrs={"placeholder": "Search by tracking URL"})
    )
    tracking_number = django_filters.CharFilter(
        lookup_expr="icontains",
        widget=forms.TextInput(attrs={"placeholder": "Search by tracking number"})
    )
    description = django_filters.CharFilter(
        lookup_expr="icontains",
        widget=forms.TextInput(attrs={"placeholder": "Search by description"})
    )

    class Meta:
        model = PrescriptionShipment
        fields = ["shipping_method", "shipment_status", "provider", "tracking_id", "tracking_url", "tracking_number",
                  "description"]
