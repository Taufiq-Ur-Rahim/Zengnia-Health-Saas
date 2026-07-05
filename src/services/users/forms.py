from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.forms import ModelForm, modelformset_factory, inlineformset_factory

from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column, Field
from django.contrib.auth.forms import UserCreationForm

from src.services.billing.models import PatientInsurance
from src.services.doctor.models import Doctor
from src.services.ehr.models import MedicalRecord, MedicalRecordDocument
from src.services.organization.models import Organization
from src.services.telepharmacy.models import Pharmacy
from src.services.users.models import User, UserAddress
from crispy_forms.layout import Div
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Column


class Row(Div):
    css_class = "row"


class UserForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)
    date_of_birth = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
    )
    role = forms.ChoiceField(
        choices=[
            ('accountant', 'Accountant'),
            ('case_handler', 'Case Handler'),
            ('receptionist', 'Receptionist'),
            ('pharmacist', 'Pharmacist'),
            ('nurse', 'Nurse'),
            ('lab_technician', 'Lab Technician'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'profile_image', 'phone_number', 'gender', 'role',
                  'date_of_birth',
                  'password']

        help_texts = {
            'first_name': 'Enter the first name of the user.',
            'last_name': 'Enter the last name of the user.',
            'email': 'Enter a valid email address.',
            'profile_image': 'Upload a profile image.',
            'phone_number': 'Enter a valid phone number.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_class = "row g-3"
        self.helper.label_class = "form-label"
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Row(
                Column('first_name', css_class='col-md-6'),
                Column('last_name', css_class='col-md-6'),
            ),
            Row(
                Column('profile_image', css_class='col-md-12'),
                Column('email', css_class='col-md-6'),
                Column('phone_number', css_class='col-md-6'),
            ),
            Row(
                Column('gender', css_class='col-md-4'),
                Column('role', css_class='col-md-4'),
                Column('date_of_birth', css_class='col-md-4'),
            ),
            Row(
                Column('password', css_class='col-md-12'),
            ),
        )


class UserAccountForm(UserCreationForm):
    first_name = forms.CharField(max_length=50, required=True)
    last_name = forms.CharField(max_length=50, required=True)
    gender = forms.ChoiceField(choices=[('male', 'Male'), ('female', 'Female'), ('other', 'Other')], required=True)
    date_of_birth = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), required=True)

    class Meta:
        model = User
        fields = ['email', 'username', 'first_name', 'last_name', 'gender', 'date_of_birth', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = True
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Row(
                Column('first_name', css_class='col-md-6'),
                Column('last_name', css_class='col-md-6'),
            ),
            Row(
                Column('email', css_class='col-md-6'),
                Column('username', css_class='col-md-6'),
            ),
            Row(
                Column('gender', css_class='col-md-6'),
                Column('date_of_birth', css_class='col-md-6'),
            ),
            Row(
                Column('password1', css_class='col-md-6'),
                Column('password2', css_class='col-md-6'),
            ),
        )


class OrganizationBasicInfoForm(forms.ModelForm):
    established_year = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), required=True)

    class Meta:
        model = Organization
        fields = ['thumbnail_image', 'name', 'tagline', 'established_year', 'accreditation']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.form_show_labels = True
        self.helper.layout = Layout(
            Row(
                Column('thumbnail_image', css_class='col-md-6'),
                Column('name', css_class='col-md-6'),
            ),
            Row(
                Column('tagline', css_class='col-md-12'),
            ),
            Row(
                Column('established_year', css_class='col-md-6'),
                Column('accreditation', css_class='col-md-6'),
            ),
        )


class OrganizationLocationForm(forms.ModelForm):
    class Meta:
        model = Organization
        fields = ['phone', 'email', 'address', 'city', 'state', 'country']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.form_show_labels = True
        self.helper.layout = Layout(
            Row(
                Column('phone', css_class='col-md-6'),
                Column('email', css_class='col-md-6'),
            ),
            Row(
                Column('country', css_class='col-md-4'),
                Column('state', css_class='col-md-4'),
                Column('city', css_class='col-md-4'),
            ),
            Row(
                Column('address', css_class='col-md-12'),
            ),
        )


class OrganizationVerificationForm(forms.ModelForm):
    license_expiry_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), required=True)

    class Meta:
        model = Organization
        fields = ['license_number', 'license_expiry_date', 'license_document', 'other_documents']


    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.form_show_labels = True
        self.helper.layout = Layout(
            Row(
                Column('license_number', css_class='col-md-6'),
                Column('license_expiry_date', css_class='col-md-6'),
            ),
            Row(
                Column('license_document', css_class='col-md-6'),
                Column('other_documents', css_class='col-md-6'),
            ),
        )


class OrganizationDetailForm(forms.ModelForm):
    class Meta:
        model = Organization
        fields = ['description', 'content']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.form_show_labels = True
        self.helper.layout = Layout(
            Row(
                Column('description', css_class='col-md-12'),
            ),
            Row(
                Column('content', css_class='col-md-12'),
            ),
        )


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['profile_image', 'first_name', 'last_name', 'username', 'phone_number', 'gender', 'date_of_birth']
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'})
        }


class OrganizationProfileForm(forms.ModelForm):
    class Meta:
        model = Organization
        fields = ['thumbnail_image', 'name', 'license_number', 'tagline', 'description', 'phone', 'address', 'city',
                  'state', 'country']


class PharmacyProfileForm(forms.ModelForm):
    class Meta:
        model = Pharmacy
        fields = [
            'name', 'address', 'phone', 'license_number', 'pharmacy_type',
        ]


class PatientAccountForm(UserCreationForm):
    email = forms.EmailField(max_length=200, required=True)

    class Meta:
        model = User
        fields = ['email', 'username', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.form_show_labels = True
        self.helper.layout = Layout(
            Row(
                Column('email', css_class='col-md-6'),
                Column('username', css_class='col-md-6'),
            ),
            Row(
                Column('password1', css_class='col-md-6'),
                Column('password2', css_class='col-md-6'),
            ),
        )


class PatientProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=50, required=True)
    last_name = forms.CharField(max_length=50, required=True)
    gender = forms.ChoiceField(choices=[('male', 'Male'), ('female', 'Female'), ('other', 'Other')], required=True)
    date_of_birth = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), required=True)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'profile_image', 'phone_number', 'gender', 'date_of_birth']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.form_show_labels = True
        self.helper.layout = Layout(
            Row(
                Column('first_name', css_class='col-md-6'),
                Column('last_name', css_class='col-md-6'),
            ),
            Row(
                Column('profile_image', css_class='col-md-6'),
                Column('phone_number', css_class='col-md-6'),
            ),
            Row(
                Column('gender', css_class='col-md-6'),
                Column('date_of_birth', css_class='col-md-6'),
            ),
        )


class PatientAddressForm(forms.ModelForm):
    class Meta:
        model = UserAddress
        fields = ["address_line1", "address_line2", "city", "state", "country", "zip_code"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.form_show_labels = True
        self.helper.layout = Layout(
            Row(
                Column('country', css_class='col-md-6'),
                Column('state', css_class='col-md-6'),
                Column('city', css_class='col-md-6'),
                Column('zip_code', css_class='col-md-6'),
            ),
            Row(
                Column('address_line1', css_class='col-md-12'),
                Column('address_line2', css_class='col-md-12'),
            ),
        )


class PatientInsuranceForm(forms.ModelForm):
    valid_from = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        required=True,
        label="Valid From"
    )
    valid_until = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        required=False,
        label="Valid Until"
    )

    class Meta:
        model = PatientInsurance
        fields = ['plan', 'policy_number', 'group_number', 'relationship',
                  'valid_from', 'valid_until', 'card_front_image', 'card_back_image']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.form_show_labels = True
        self.helper.layout = Layout(
            Row(
                Column('plan', css_class='col-md-6'),
                Column('relationship', css_class='col-md-6'),
            ),
            Row(
                Column('policy_number', css_class='col-md-6'),
                Column('group_number', css_class='col-md-6'),
            ),
            Row(
                Column('valid_from', css_class='col-md-6'),
                Column('valid_until', css_class='col-md-6'),
            ),
            Row(
                Column('card_front_image', css_class='col-md-6'),
                Column('card_back_image', css_class='col-md-6'),
            ),
        )


class MedicalRecordForm(forms.ModelForm):
    class Meta:
        model = MedicalRecord
        fields = ['specialty', 'record_type', 'title', 'description', 'date_performed']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.form_show_labels = True
        self.helper.layout = Layout(
            Row(
                Column('specialty', css_class='col-md-6'),
                Column('record_type', css_class='col-md-6'),
            ),
            Row(
                Column('title', css_class='col-md-12'),
            ),
            Row(
                Column('description', css_class='col-md-12'),
            ),
            Row(
                Column('date_performed', css_class='col-md-6'),
            ),
        )


class MedicalRecordDocumentForm(forms.ModelForm):
    class Meta:
        model = MedicalRecordDocument
        fields = ['file', 'description']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.form_show_labels = True
        self.helper.layout = Layout(
            Row(
                Column('file', css_class='col-md-6'),
                Column('description', css_class='col-md-6'),
            ),
        )


MedicalRecordFormSet = modelformset_factory(
    MedicalRecord,
    form=MedicalRecordForm,
    extra=1,
    can_delete=True
)

MedicalRecordDocumentFormSet = inlineformset_factory(
    MedicalRecord,
    MedicalRecordDocument,
    form=MedicalRecordDocumentForm,
    extra=1,
    can_delete=True
)
