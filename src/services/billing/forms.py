# forms.py
import secrets
import string

from django import forms
from django.contrib import messages
from django.core.mail import send_mail
from django.urls import reverse
from core import settings
from .models import InsuranceClaim
from ..organization.models import OrganizationMember
from ..telepharmacy.forms import UserCreationForm
from ..users.models import User
from ...core.forms import get_dynamic_crispy_form


class ProcessClaimForm(forms.Form):
    amount_paid = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=True,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    patient_responsibility = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=True,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    status = forms.ChoiceField(
        choices=[
            ('paid', 'Paid'),
            ('denied', 'Denied'),
            ('additional_info', 'Additional Info Required')
        ],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3})
    )

    def clean(self):
        cleaned_data = super().clean()
        amount_paid = cleaned_data.get('amount_paid')
        patient_responsibility = cleaned_data.get('patient_responsibility')

        if amount_paid is not None and patient_responsibility is not None:
            # For denied claims, amount paid should be 0
            if cleaned_data.get('status') == 'denied' and amount_paid != 0:
                self.add_error('amount_paid', 'Amount paid must be 0 for denied claims.')

            # For paid claims, validate the amounts
            if cleaned_data.get('status') == 'paid':
                if amount_paid < 0:
                    self.add_error('amount_paid', 'Amount paid cannot be negative.')
                if patient_responsibility < 0:
                    self.add_error('patient_responsibility', 'Patient responsibility cannot be negative.')

        return cleaned_data


def generate_random_password(length=12):
    """Generate a secure random password"""
    characters = string.ascii_letters + string.digits + string.punctuation
    return ''.join(secrets.choice(characters) for _ in range(length))


class BillerCreationForm(forms.ModelForm):
    """Biller-specific form that handles password creation and email sending"""

    class Meta:
        model = User
        fields = ['email', 'username', 'first_name', 'last_name', 'phone_number', 'gender', 'date_of_birth']
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'})
        }

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)

        # Remove any password-related fields if they exist
        password_fields = ['password1', 'password2', 'password']
        for field_name in password_fields:
            if field_name in self.fields:
                self.fields.pop(field_name)

        # Set required fields
        self.fields['email'].required = True
        self.fields['username'].required = True

    def clean_email(self):
        """Validate email uniqueness"""
        email = self.cleaned_data.get('email')
        if email and User.objects.filter(email=email).exists():
            raise forms.ValidationError("A user with this email already exists.")
        return email

    def clean_username(self):
        """Validate username uniqueness"""
        username = self.cleaned_data.get('username')
        if username and User.objects.filter(username=username).exists():
            raise forms.ValidationError("A user with this username already exists.")
        return username

    def save(self, commit=True):
        """Override save to handle biller-specific logic, password creation, and email sending"""
        user = super().save(commit=False)
        user.role = 'biller'
        password = generate_random_password()
        user.is_organizational = True
        user.set_password(password)
        user.save()
        # Get the organization of the current logged-in owner
        organization = self.request.user.get_organization()

        # Create organization member entry
        OrganizationMember.objects.get_or_create(
            organization=organization,
            user=user,
            role="biller"
        )

        self.send_welcome_email(user, password)
        return user, password

    def send_welcome_email(self, user, password):
        """Send welcome email with login credentials"""
        if not self.request:
            return  # Cannot send email without request object

        subject = f'Your Biller Account Has Been Created '

        message = f"""
        Dear {user.get_full_name_or_username()},

        Your biller account has been successfully created.

        Login Details:
        Email: {user.email}
        Password: {password}

        Please use the following link to log in:
        {self.request.build_absolute_uri(reverse('account_login'))}

        For security reasons, we strongly recommend that you change your password after your first login.

        If you have any questions or need assistance, please contact the system administrator.

        Best regards,
        'The Administration Team'
        """

        try:
            send_mail(
                subject=subject,
                message=message.strip(),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )
            return True
        except Exception as e:
            # Log the error or handle it appropriately
            if self.request:
                messages.error(
                    self.request,
                    f"Failed to send email to {user.email}: {str(e)}"
                )
            return False
