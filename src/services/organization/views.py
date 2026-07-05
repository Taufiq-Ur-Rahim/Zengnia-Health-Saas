from django.core.paginator import Paginator
from django.db import models
from django.views.generic import ListView, DetailView
from src.core.mixins import AjaxCRUDView
from src.services.billing.mixins import GenericListViewMixin, GenericDeleteViewMixin
from src.services.organization.filters import DepartmentFilter, OrganizationFilter
from src.services.organization.forms import DepartmentForm
from src.services.organization.models import Department, Organization


# -------------------------
# Department  Views
# -------------------------
class DepartmentListView(GenericListViewMixin):
    model = Department
    form_class = DepartmentForm
    filter_class = DepartmentFilter


class DepartmentCreateView(AjaxCRUDView):
    model = Department
    form_class = DepartmentForm


class DepartmentUpdateView(AjaxCRUDView):
    model = Department
    form_class = DepartmentForm


class DepartmentDeleteView(GenericDeleteViewMixin):
    model = Department
    redirect_url = "organization:department_list"


class OrganizationListView(ListView):
    model = Organization
    template_name = "organization/organization_list.html"
    paginate_by = 20

    def get_context_data(self, **kwargs):
        context = super(OrganizationListView, self).get_context_data(**kwargs)
        organization = OrganizationFilter(self.request.GET, queryset=Organization.objects.all())
        context['filter_form'] = organization.form
        paginator = Paginator(organization.qs, 20)
        page_number = self.request.GET.get('page')
        user_page_object = paginator.get_page(page_number)
        context['object_list'] = user_page_object
        return context


class OrganizationDetail(DetailView):
    model = Organization
    template_name = 'organization/organization_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        organization = self.object

        # Get all doctors for this organization
        doctors = organization.doctors.filter(is_active=True).select_related(
            'user', 'doctor_department'
        )

        # Apply filters
        department_filter = self.request.GET.get('department')
        if department_filter:
            doctors = doctors.filter(doctor_department_id=department_filter)

        specialty_filter = self.request.GET.get('specialty')
        if specialty_filter:
            doctors = doctors.filter(specialist__icontains=specialty_filter)

        experience_filter = self.request.GET.get('experience')
        if experience_filter:
            doctors = doctors.filter(experience__gte=int(experience_filter))

        search_query = self.request.GET.get('search')
        if search_query:
            doctors = doctors.filter(
                models.Q(user__first_name__icontains=search_query) |
                models.Q(user__last_name__icontains=search_query) |
                models.Q(specialist__icontains=search_query) |
                models.Q(qualification__icontains=search_query)
            )

        # Get unique departments and specialties for filters
        departments = organization.doctors.values(
            'doctor_department__id', 'doctor_department__name'
        ).distinct()

        specialties = organization.doctors.exclude(
            specialist__isnull=True
        ).values_list('specialist', flat=True).distinct()

        # Pagination
        paginator = Paginator(doctors, 9)  # Show 9 doctors per page
        page_number = self.request.GET.get('page')
        doctors_page = paginator.get_page(page_number)

        context['doctors'] = doctors_page
        context['departments'] = departments
        context['specialties'] = specialties
        context['department_count'] = departments.count()

        return context