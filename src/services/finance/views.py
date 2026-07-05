from django.contrib import messages
from django.db.models import Sum
from django.shortcuts import render, redirect
from django.views import View
from django.views.generic import TemplateView

from src.apps.stripe.bll import get_connect_wallet_balance
from src.core.forms import get_dynamic_crispy_form
from src.core.mixins import AjaxCRUDView
from src.services.finance.filters import TransactionFilter, ChargeFilter, WithdrawalFilter
from src.services.finance.mixins import GenericListViewMixin
from src.services.finance.models import Transaction, Charge, Withdrawal


class WalletView(TemplateView):
    template_name = 'finance/wallet.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        wallet = self.request.user.get_user_wallet()


        context['available_balance'] = round(wallet.balance_available, 1)
        context['pending_balance'] = round(1)
        context['outstanding_charges'] = round(wallet.outstanding_charges, 1)

        return context


class WalletRefreshView(View):

    def dispatch(self, request, *args, **kwargs):
        if request.user.get_user_wallet().is_stripe_account_active():
            get_connect_wallet_balance(request.user)
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        messages.success(request, 'Wallet balance has been refreshed')
        return redirect('finance:wallet')


class TransactionListView(GenericListViewMixin):
    model = Transaction
    filter_class = TransactionFilter

    def get_queryset(self):
        return self.model.objects.filter(user=self.request.user)


class ChargeListView(GenericListViewMixin):
    model = Charge
    filter_class = ChargeFilter

    def get_queryset(self):
        return self.model.objects.filter(user=self.request.user)


class WithdrawalListView(GenericListViewMixin):
    filter_class = WithdrawalFilter
    model = Withdrawal
    form_class = get_dynamic_crispy_form(Withdrawal, exclude=['description', 'status', 'user'])

    def get_queryset(self):
        return self.model.objects.filter(user=self.request.user)


class WithdrawalCreateView(AjaxCRUDView):
    model = Withdrawal
    form_class = get_dynamic_crispy_form(Withdrawal, exclude=['description', 'status', 'user'])

    def post_additional_data(self, instance):
        instance.user = self.request.user
