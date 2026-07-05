import django_filters
from django import forms
from .models import (
    InsuranceProvider, InsurancePlan, PatientInsurance, Invoice, InsuranceClaim,
    Payment, Refund, ClaimRequest
)


class InsuranceProviderFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(
        lookup_expr='icontains',
        label='Provider Name',
        widget=forms.TextInput(attrs={'placeholder': 'Search by name'})
    )
    contact_email = django_filters.CharFilter(
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'placeholder': 'Search by email'})
    )
    is_active = django_filters.BooleanFilter()

    class Meta:
        model = InsuranceProvider
        fields = ['name', 'contact_email', 'is_active']


class InsurancePlanFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'placeholder': 'Plan name'})
    )
    provider__name = django_filters.CharFilter(
        lookup_expr='icontains',
        label='Provider Name',
        widget=forms.TextInput(attrs={'placeholder': 'Provider name'})
    )
    is_active = django_filters.BooleanFilter()

    class Meta:
        model = InsurancePlan
        fields = ['name', 'provider', 'is_active']


class PatientInsuranceFilter(django_filters.FilterSet):
    patient__email = django_filters.CharFilter(
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'placeholder': 'Patient email'})
    )
    policy_number = django_filters.CharFilter(
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'placeholder': 'Policy number'})
    )
    valid_from = django_filters.DateFilter(
        widget=forms.DateInput(attrs={'placeholder': 'Valid from', 'type': 'date'})
    )
    valid_until = django_filters.DateFilter(
        widget=forms.DateInput(attrs={'placeholder': 'Valid until', 'type': 'date'})
    )

    class Meta:
        model = PatientInsurance
        fields = ['patient', 'plan', 'policy_number', 'valid_from', 'valid_until']


class ClaimRequestFilter(django_filters.FilterSet):
    patient__email = django_filters.CharFilter(
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'placeholder': 'Patient email'})
    )
    invoice__invoice_number = django_filters.CharFilter(
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'placeholder': 'Invoive number'})
    )

    class Meta:
        model = ClaimRequest
        fields = ['patient__email', 'invoice__invoice_number', 'status']


class InvoiceFilter(django_filters.FilterSet):
    invoice_number = django_filters.CharFilter(
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'placeholder': 'Invoice number'})
    )
    patient__email = django_filters.CharFilter(
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'placeholder': 'Patient email'})
    )
    status = django_filters.ChoiceFilter(
        choices=Invoice.STATUS_CHOICES,
        empty_label='Select Status'
    )

    class Meta:
        model = Invoice
        fields = ['patient', 'status', 'invoice_number']


class InsuranceClaimFilter(django_filters.FilterSet):
    status = django_filters.ChoiceFilter(
        choices=InsuranceClaim._meta.get_field('status').choices,
        empty_label='Any Status'
    )
    invoice__invoice_number = django_filters.CharFilter(
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'placeholder': 'Invoice number'})
    )

    class Meta:
        model = InsuranceClaim
        fields = ['status', ]


class PaymentFilter(django_filters.FilterSet):
    invoice__invoice_number = django_filters.CharFilter(
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'placeholder': 'Invoice number'})
    )

    method = django_filters.ChoiceFilter(
        choices=Payment.PAYMENT_METHODS,
        empty_label='Select Payment Method'
    )

    class Meta:
        model = Payment
        fields = ['method']


class RefundFilter(django_filters.FilterSet):
    status = django_filters.ChoiceFilter(
        choices=Refund.STATUS_CHOICES,
        empty_label='Select Status'
    )
    patient__email = django_filters.CharFilter(
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'placeholder': 'Patient email'})
    )

    class Meta:
        model = Refund
        fields = ['status', ]
