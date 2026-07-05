import django_filters
from django import forms
from django.forms import TextInput

from src.services.organization.models import Department, Organization


class DepartmentFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(lookup_expr='icontains',
                                     widget=TextInput(attrs={'placeholder': 'Enter Department Name'}))
    department_code = django_filters.CharFilter(lookup_expr='icontains',
                                                widget=TextInput(attrs={'placeholder': 'Enter Department Code'}))
    department_email = django_filters.CharFilter(lookup_expr='icontains',
                                                 widget=TextInput(attrs={'placeholder': 'Enter Department Email'}))
    department_phone = django_filters.CharFilter(lookup_expr='icontains',
                                                 widget=TextInput(attrs={'placeholder': 'Enter Department Phone'}))

    class Meta:
        model = Department
        fields = ['name', 'department_code', 'department_email', 'department_phone']


class OrganizationFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'placeholder': 'Enter Organization Name'})
    )
    city = django_filters.CharFilter(
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'placeholder': 'Enter City Name'})
    )
    state = django_filters.CharFilter(
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'placeholder': 'Enter State'})
    )
    country = django_filters.CharFilter(
        field_name="country__name",
        lookup_expr='icontains',
        widget=forms.TextInput(attrs={'placeholder': 'Enter Country Name'})
    )

    class Meta:
        model = Organization
        fields = [
            "name",
            "city",
            "state",
            "country",
        ]
