import django_filters
from django import forms

from src.apps.stripe.models import StripeCustomer, Payout, Transfer, Subscription


class StripeCustomerFilter(django_filters.FilterSet):
    user__username = django_filters.CharFilter(
        field_name='user__username',
        lookup_expr='icontains',  # Use 'icontains' for partial matching
        label='User Name',
        widget=forms.TextInput(attrs={'placeholder': 'User name', 'class': 'form-control'}),
    )

    class Meta:
        model = StripeCustomer
        fields = ('user__username',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


class SubscriptionFilter(django_filters.FilterSet):
    class Meta:
        model = Subscription
        fields = [
            'customer__user__username', 'customer__user__email'
        ]


class PayoutFilter(django_filters.FilterSet):
    status = django_filters.ChoiceFilter(
        choices=Payout.PAYOUT_STATUS_CHOICES,
        label="Payout Status"
    )

    class Meta:
        model = Payout
        fields = ['status']


class TransferFilter(django_filters.FilterSet):
    id = django_filters.CharFilter(
        field_name="id",
        lookup_expr="icontains",  # allows partial & case-insensitive matching
        label="Transfer ID"
    )

    class Meta:
        model = Transfer
        fields = ['id']
