import django_filters
from django.forms import TextInput

from src.services.users.models import  User



class UserFilter(django_filters.FilterSet):
    first_name = django_filters.CharFilter(lookup_expr='icontains',
                                           widget=TextInput(attrs={'placeholder': 'Search by first name'}))
    last_name = django_filters.CharFilter(lookup_expr='icontains',
                                          widget=TextInput(attrs={'placeholder': 'Search by last name'}))
    email = django_filters.CharFilter(lookup_expr='icontains',
                                      widget=TextInput(attrs={'placeholder': 'Search by email'}))

    role = django_filters.ChoiceFilter(
        choices=[
            ('accountant', 'Accountant'),
            ('case_handler', 'Case Handler'),
            ('receptionist', 'Receptionist'),
            ('pharmacist', 'Pharmacist'),
            ('nurse', 'Nurse'),
            ('patient', 'Patient'),
        ],
        label='Role',
        empty_label='Select role',
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
