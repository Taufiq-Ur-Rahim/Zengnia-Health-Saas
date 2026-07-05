# apps/demo/forms.py
from django import forms

from src.core.models import DemoRequest


class DemoRequestForm(forms.ModelForm):
    class Meta:
        model = DemoRequest
        fields = ['name', 'email', 'company', 'product', 'message']
