import django_filters
from django import forms
from django.db.models import Q

from src.services.doctor.models import Doctor, DoctorServices
from src.services.organization.models import Organization
# from src.services.telepharmacy.models import Product, ProductCategory, ProductBrand
from django.utils import timezone


# class ProductFilter(django_filters.FilterSet):
#     # Search filter
#     search = django_filters.CharFilter(
#         method='filter_search',
#         label='Search Products',
#         widget=forms.TextInput(attrs={
#             'placeholder': 'Search products...',
#             'class': 'form-control'
#         })
#     )

#     # Category filter
#     category = django_filters.ModelMultipleChoiceFilter(
#         queryset=ProductCategory.objects.filter(is_active=True),
#         label='Categories',
#         widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'})
#     )

#     # Brand filter
#     brand = django_filters.ModelMultipleChoiceFilter(
#         queryset=ProductBrand.objects.filter(is_active=True),
#         label='Brands',
#         widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'})
#     )

#     # Product type filter
#     type = django_filters.MultipleChoiceFilter(
#         choices=Product.PRODUCT_TYPE_CHOICES,
#         label='Product Type',
#         widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'})
#     )

#     # Price range filters
#     price_min = django_filters.NumberFilter(
#         field_name='selling_price',
#         lookup_expr='gte',
#         label='Min Price',
#         widget=forms.NumberInput(attrs={
#             'placeholder': 'Min Price',
#             'class': 'form-control'
#         })
#     )

#     price_max = django_filters.NumberFilter(
#         field_name='selling_price',
#         lookup_expr='lte',
#         label='Max Price',
#         widget=forms.NumberInput(attrs={
#             'placeholder': 'Max Price',
#             'class': 'form-control'
#         })
#     )

#     # Availability filters
#     in_stock = django_filters.BooleanFilter(
#         method='filter_in_stock',
#         label='In Stock',
#         widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
#     )

#     available_today = django_filters.BooleanFilter(
#         method='filter_available_today',
#         label='Available Today',
#         widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
#     )

#     # Rating filter
#     min_rating = django_filters.NumberFilter(
#         method='filter_min_rating',
#         label='Minimum Rating',
#         widget=forms.Select(
#             choices=[(i, f'{i} Star{"s" if i > 1 else ""}') for i in range(1, 6)],
#             attrs={'class': 'form-select'}
#         )
#     )

#     # Sorting
#     ordering = django_filters.OrderingFilter(
#         fields=(
#             ('name', 'name'),
#             ('selling_price', 'price'),
#             ('created_at', 'date'),
#         ),
#         field_labels={
#             'name': 'Name (A-Z)',
#             '-name': 'Name (Z-A)',
#             'selling_price': 'Price (Low to High)',
#             '-selling_price': 'Price (High to Low)',
#             'created_at': 'Oldest First',
#             '-created_at': 'Newest First',
#         },
#         widget=forms.Select
#     )

#     class Meta:
#         model = Product
#         fields = []

#     def filter_search(self, queryset, name, value):
#         """Custom search filter that searches across multiple fields"""
#         if value:
#             return queryset.filter(
#                 Q(name__icontains=value) |
#                 Q(vendor__name__icontains=value) |
#                 Q(description__icontains=value) |
#                 Q(category__name__icontains=value) |
#                 Q(brand__name__icontains=value) |
#                 Q(strength__icontains=value)
#             )
#         return queryset

#     def filter_in_stock(self, queryset, name, value):
#         """Filter products that are in stock"""
#         if value:
#             return queryset.filter(quantity__gt=0)
#         return queryset

#     def filter_available_today(self, queryset, name, value):
#         """Filter products available today (in stock and not expired)"""
#         if value:
#             from django.utils import timezone
#             today = timezone.now().date()
#             return queryset.filter(
#                 Q(quantity__gt=0) & (Q(expiry_date__isnull=True) | Q(expiry_date__gte=today))
#             )
#         return queryset

#     def filter_min_rating(self, queryset, name, value):
#         """Filter products with minimum rating"""
#         if value:
#             return queryset.annotate(
#                 avg_rating=Avg('reviews__rating')
#             ).filter(avg_rating__gte=value)
#         return queryset


class OrganizationFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(
        label='Name',
        widget=forms.TextInput(attrs={
            'placeholder': 'Search Clinics',
            'class': 'form-control'
        })
    )
    class Meta:
        model = Organization
        fields = ['name']

class DoctorFilter(django_filters.FilterSet):
    # Name filter (search by name, username, or email)
    name = django_filters.CharFilter(
        method='filter_name',
        label='Name',
        widget=forms.TextInput(attrs={'placeholder': 'Type A Name', 'class': 'form-control'})
    )

    # Service filter (filters by service name across all doctors)
    service = django_filters.ChoiceFilter(
        method='filter_service',
        label='Services',
        choices=(),  # populated in __init__ with distinct service names
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    # Facility filter (select organization/clinic/hospital)
    facility = django_filters.ModelChoiceFilter(
        queryset=Organization.objects.filter(is_active=True),
        field_name='organization',
        label='Facility',
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    # Location filter (search by city)
    location = django_filters.CharFilter(
        method='filter_location',
        label='Location',
        widget=forms.TextInput(attrs={'placeholder': 'Type Address, State or City', 'class': 'form-control'})
    )

    # Specialist filter (as choice tags populated dynamically)
    specialist = django_filters.ChoiceFilter(
        field_name='specialist',
        lookup_expr='exact',
        label='Specialist',
        choices=(),  # populated in __init__
    )

    class Meta:
        model = Doctor
        fields = ['name', 'service', 'facility', 'location', 'specialist']

    def filter_name(self, queryset, name, value):
        if value:
            value = value.strip()
            return queryset.filter(
                Q(user__username__icontains=value) |
                Q(user__first_name__icontains=value) |
                Q(user__last_name__icontains=value) |
                Q(user__email__icontains=value)
            )
        return queryset
    
    def filter_location(self, queryset, name, value):
        if value:
            value = value.strip()
            return queryset.filter(
                Q(organization__address__icontains=value) |
                Q(organization__state__icontains=value) |
                Q(organization__city__icontains=value)
            )
        return queryset

    def __init__(self, data=None, queryset=None, request=None, prefix=None):
        super().__init__(data=data, queryset=queryset, request=request, prefix=prefix)
        # Populate specialist choices from distinct Doctor.specialist values
        try:
            distinct_specialists = (
                Doctor.objects
                .exclude(specialist__isnull=True)
                .exclude(specialist__exact='')
                .values_list('specialist', flat=True)
                .distinct()
                .order_by('specialist')
            )
            choices = [(s, s) for s in distinct_specialists]
            # Update filter choices (without empty) and form widget (with empty 'All')
            self.filters['specialist'].extra['choices'] = choices
            choices_with_empty = [('', 'All')] + choices
            self.form.fields['specialist'].widget.choices = choices_with_empty
            self.form.fields['specialist'].required = False
        except Exception:
            # If anything goes wrong, default to no choices and not required
            self.filters['specialist'].extra['choices'] = []
            if 'specialist' in self.form.fields:
                self.form.fields['specialist'].widget.choices = [('', 'All')]
                self.form.fields['specialist'].required = False

        # Populate service choices from distinct DoctorServices.service_name values
        try:
            distinct_services = (
                DoctorServices.objects
                .filter(is_active=True)
                .exclude(service_name__isnull=True)
                .exclude(service_name__exact='')
                .values_list('service_name', flat=True)
                .distinct()
                .order_by('service_name')
            )
            service_choices = [(s, s) for s in distinct_services]
            self.filters['service'].extra['choices'] = service_choices
            self.form.fields['service'].widget.choices = [('', 'All')] + service_choices
            self.form.fields['service'].required = False
        except Exception:
            self.filters['service'].extra['choices'] = []
            if 'service' in self.form.fields:
                self.form.fields['service'].widget.choices = [('', 'All')]
                self.form.fields['service'].required = False

    def filter_service(self, queryset, name, value):
        if value:
            return queryset.filter(doctor_services__service_name=value).distinct()
        return queryset