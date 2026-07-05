# forms.py
from django import forms
from .models import ZoomConfig


class ZoomConfigForm(forms.ModelForm):
    """Form for ZoomConfig model"""

    class Meta:
        model = ZoomConfig
        fields = ['zoom_client_id', 'zoom_client_secret', 'zoom_account_id']
        widgets = {
            'zoom_client_id': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter Zoom Client ID'
            }),
            'zoom_client_secret': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter Zoom Client Secret',
                'type': 'password'
            }),
            'zoom_account_id': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter Zoom Account ID'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make fields required
        self.fields['zoom_client_id'].required = True
        self.fields['zoom_client_secret'].required = True
        self.fields['zoom_account_id'].required = True