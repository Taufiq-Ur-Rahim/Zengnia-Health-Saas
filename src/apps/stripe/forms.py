from django.forms import ModelForm

from src.apps.saas.models import Refund

from django import forms
from src.apps.saas.models import Refund


class BaseRefundForm(forms.ModelForm):
    class Meta:
        model = Refund
        fields = ['amount', 'reason', 'description']

    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        # Implement common  for the amount if needed
        return amount


class OnboardingRefundForm(BaseRefundForm):
    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        if amount <= 0 or amount > 350:
            raise forms.ValidationError("Amount must be greater than zero and less than 350.")
        return amount
