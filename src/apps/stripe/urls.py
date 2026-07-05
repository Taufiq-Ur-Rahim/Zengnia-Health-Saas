from django.urls import path
from django.views.generic import TemplateView

from .views import (
    StripeWebHook,
    SubscriptionListView, SubscriptionCreateView, SubscriptionCancelView,
    ConnectAccountView, ConnectWalletView, ConnectWalletVisitView, ConnectWalletCreateView,
    PayoutListView, TransferListView, PaymentMethodListView,
    PaymentMethodCreateView, PaymentMethodSetDefaultView, PaymentMethodDeleteView, PaymentMethodCompleteView,
    SubscriptionReactivateView, SubscriptionRetryPaymentView, SubscriptionCompletePaymentView, SubscriptionPauseView,
    SubscriptionResumeView
)

app_name = 'stripe'

urlpatterns = [
    path('subscriptions/', SubscriptionListView.as_view(), name='subscription_list'),
    path('subscription/create/', SubscriptionCreateView.as_view(), name='subscription-create'),
    path('subscription/<str:subscription_id>/cancel/', SubscriptionCancelView.as_view(), name='subscription-cancel'),
    path('subscription/<str:subscription_id>/reactivate/', SubscriptionReactivateView.as_view(),
         name='subscription-reactivate'),
    path('subscription/<str:subscription_id>/pause/', SubscriptionPauseView.as_view(), name='subscription-pause'),
    path('subscription/<str:subscription_id>/resume/', SubscriptionResumeView.as_view(), name='subscription-resume'),
    path('subscription/<str:subscription_id>/retry-payment/', SubscriptionRetryPaymentView.as_view(),
         name='subscription-retry-payment'),
    path('subscription/<str:subscription_id>/complete-payment/', SubscriptionCompletePaymentView.as_view(),
         name='subscription-complete-payment'),
    path('subscription/error/', TemplateView.as_view(template_name='stripe/subscription_error.html'),
         name='subscription-error'),
]

urlpatterns += [
    path('payment-methods/', PaymentMethodListView.as_view(), name='payment-methods-list'),
    path('payment-methods/create/', PaymentMethodCreateView.as_view(), name='paymentmethod_create'),
    path('payment-methods/<payment_method_id>/set-default/', PaymentMethodSetDefaultView.as_view(),
         name='payment-methods-set-default'),
    path('payment-methods/<payment_method_id>/delete/', PaymentMethodDeleteView.as_view(),
         name='payment-methods-delete'),
    path('payment-methods/complete/', PaymentMethodCompleteView.as_view(), name='payment-methods-complete'),
]

urlpatterns += [

    path('connect-account/', ConnectAccountView.as_view(), name='connect-account'),
    path('connect-wallet/', ConnectWalletView.as_view(), name='connect-wallet'),

    path('connect-wallet/create/', ConnectWalletCreateView.as_view(), name='connect-wallet-create'),
    path('connect-wallet/visit/', ConnectWalletVisitView.as_view(), name='connect-wallet-visit'),
    path('payouts/', PayoutListView.as_view(), name='payout_list'),
    path('transfers/', TransferListView.as_view(), name='transfer_list'),

]

# WEBHOOK END POINT
urlpatterns += [
    path('hook/', StripeWebHook.as_view(), name='stripe-webhook'),
]
