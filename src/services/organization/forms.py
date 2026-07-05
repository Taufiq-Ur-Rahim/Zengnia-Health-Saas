from crispy_forms.bootstrap import FormActions
from crispy_forms.layout import Div, Layout, Column, Field, HTML, Submit
from django import forms
from django.forms import DateInput, DateTimeInput
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Column, Submit, HTML

from src.services.organization.models import Department


class Row(Div):
    css_class = "row"


# ---------------------------
# BloodBank Form
# ---------------------------
class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = [
            'name',
            'department_code',
            'department_head',
            'department_email',
            'department_phone',
            'description',
            'is_active',
        ]

        widgets = {
            'department_email': forms.EmailInput(attrs={'placeholder': 'Department Email'}),
            'department_phone': forms.TextInput(attrs={'placeholder': 'Department Phone'}),
            'description': forms.Textarea(attrs={'placeholder': 'Description'}),
        }
        help_texts = {
            'name': 'Enter the name of the department.',
            'department_code': 'Enter the unique code for the department.',
            'department_head': 'Select the head of the department.',
            'department_email': 'Enter the email address for the department.',
            'department_phone': 'Enter the phone number for the department.',
            'description': 'Enter a brief description of the department.',
            'is_active': 'Is this department currently active?',
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Row(
                Column('name', css_class='col-md-6 mb-3'),
                Column('department_code', css_class='col-md-6 mb-3'),
            ),
            Row(
                Column('department_head', css_class='col-md-6 mb-3'),
                Column('department_email', css_class='col-md-6 mb-3'),
            ),
            Row(
                Column('department_phone', css_class='col-md-6 mb-3'),
                Column('is_active', css_class='col-md-6 mb-3'),
            ),
            Row(
                Column('description', css_class='col-md-12 mb-3'),
            ),
        )







