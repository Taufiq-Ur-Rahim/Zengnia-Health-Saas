from django.urls import path
from .views import WalletView, WalletRefreshView, ChargeListView, TransactionListView, WithdrawalListView, \
    WithdrawalCreateView

app_name = "finance"

urlpatterns = [
    path('finance/wallet/', WalletView.as_view(), name='wallet'),
    path('wallet/refresh/', WalletRefreshView.as_view(), name='wallet_refresh'),

    path('charge/', ChargeListView.as_view(), name='charge_list'),
    path('transaction/', TransactionListView.as_view(), name='transaction_list'),

    path('withdrawals/', WithdrawalListView.as_view(), name='withdrawal_list'),
    path('withdrawal/create/', WithdrawalCreateView.as_view(), name='withdrawal_create'),

]
