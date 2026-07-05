import django_filters

from src.services.finance.models import Charge, Transaction, Withdrawal


# VERIFIED
class ChargeFilter(django_filters.FilterSet):
    class Meta:
        model = Charge
        fields = [
            'fee_type', 'status'
        ]


class TransactionFilter(django_filters.FilterSet):
    class Meta:
        model = Transaction
        fields = [
            'transaction_type', 'status'
        ]


class WithdrawalFilter(django_filters.FilterSet):
    class Meta:
        model = Withdrawal
        fields = {
            'withdrawal_type', 'status'
        }
