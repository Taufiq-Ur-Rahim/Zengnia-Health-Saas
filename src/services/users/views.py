import os

from django.contrib import messages
from django.contrib.admin.forms import AdminPasswordChangeForm
from django.contrib.auth.views import PasswordChangeView
from django.core.files.storage import FileSystemStorage
from django.shortcuts import redirect, get_object_or_404, render
from django.urls import reverse_lazy
from django.views import View

from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import UpdateView, DetailView
from formtools.wizard.views import SessionWizardView

from core import settings
from src.core.mixins import AjaxCRUDView
from src.services.billing.forms import BillerCreationForm
from src.services.ehr.models import MedicalRecord
from src.services.organization.models import Organization
from src.services.telepharmacy.models import Pharmacy
from src.services.users.filters import UserFilter
from src.services.users.forms import UserForm, \
    UserAccountForm, UserProfileForm, PharmacyProfileForm, \
    OrganizationProfileForm, OrganizationBasicInfoForm, OrganizationLocationForm, OrganizationVerificationForm, \
    OrganizationDetailForm, PatientAccountForm, PatientProfileForm, PatientInsuranceForm, MedicalRecordFormSet, \
    MedicalRecordDocumentFormSet, PatientAddressForm
from src.services.users.mixins import GenericListViewMixin, GenericDeleteViewMixin, GenericDetailViewMixin, \
    GenericCreateViewMixin
from src.services.users.models import User


# DONE: VERIFIED
class CrossAuthView(View):

    def get(self, request):
        # 1: check if user is staff or something
        user = request.user

        if not user.is_authenticated:
            return redirect('account_login')
        if request.user.is_superuser:
            return redirect('/admin/')
        if request.user.role == "owner":
            return redirect('analytics:dashboard')

        if request.user.role == "pharmacist":
            return redirect('analytics:billing_list')

        if request.user.role == "doctor":
            return redirect('analytics:telemedicine_list')

        if request.user.role == "biller":
            return redirect('analytics:billing_list')

        return redirect('analytics:patient_dashboard')


class OrganizationSignupWizardView(SessionWizardView):
    form_list = [
        UserAccountForm,
        OrganizationBasicInfoForm,
        OrganizationLocationForm,
        OrganizationVerificationForm,
        OrganizationDetailForm,
    ]
    template_name = "users/register.html"
    file_storage = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, 'tmp'))

    def done(self, form_list, **kwargs):
        account_form = form_list[0]
        basic_info = form_list[1]
        location_info = form_list[2]
        verification_info = form_list[3]
        detail_info = form_list[4]

        # ✅ Create User
        user = account_form.save(commit=False)
        user.role = "owner"
        user.first_name = account_form.cleaned_data['first_name']
        user.last_name = account_form.cleaned_data['last_name']
        user.gender = account_form.cleaned_data['gender']
        user.date_of_birth = account_form.cleaned_data['date_of_birth']
        user.save()
        org = Organization.objects.get(owned_by=user)
        org.name = basic_info.cleaned_data['name']
        org.thumbnail_image = basic_info.cleaned_data['thumbnail_image']
        org.tagline = basic_info.cleaned_data.get('tagline')
        org.established_year = basic_info.cleaned_data.get('established_year')
        org.accreditation = basic_info.cleaned_data.get('accreditation')
        org.phone = location_info.cleaned_data['phone']
        org.email = location_info.cleaned_data['email']
        org.address = location_info.cleaned_data['address']
        org.city = location_info.cleaned_data['city']
        org.state = location_info.cleaned_data['state']
        org.country = location_info.cleaned_data['country']
        org.license_number = verification_info.cleaned_data.get('license_number')
        org.license_expiry_date = verification_info.cleaned_data.get('license_expiry_date')
        org.license_document = verification_info.cleaned_data.get('license_document')
        org.other_documents = verification_info.cleaned_data.get('other_documents')
        org.description = detail_info.cleaned_data.get('description')
        org.content = detail_info.cleaned_data.get('content')
        org.is_completed = True
        org.save()
        messages.success(self.request, "The account has been created successfully. Kindly complete it.")
        return redirect('account_login')


FORMS = [
    ("profile", PatientProfileForm),
    ("account", PatientAccountForm),
    ("address", PatientAddressForm),
    ("insurance", PatientInsuranceForm),
]


class PatientSignupWizardView(SessionWizardView):
    form_list = FORMS
    file_storage = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, 'tmp'))
    template_name = "users/patient_register.html"

    def done(self, form_list, **kwargs):
        profile_form = form_list[0]
        account_form = form_list[1]
        address_form = form_list[2]
        insurance_form = form_list[3]
        # Create Patient User
        user = account_form.save(commit=False)
        user.role = "patient"
        user.is_organizational = False
        user.first_name = profile_form.cleaned_data['first_name']
        user.last_name = profile_form.cleaned_data['last_name']
        user.gender = profile_form.cleaned_data['gender']
        user.date_of_birth = profile_form.cleaned_data['date_of_birth']
        user.profile_image = profile_form.cleaned_data.get('profile_image')
        user.phone_number = profile_form.cleaned_data.get('phone_number')
        user.save()

        # Address
        address = address_form.save(commit=False)
        address.user = user
        address.save()

        # Insurance
        insurance = insurance_form.save(commit=False)
        insurance.patient = user
        insurance.save()

        messages.success(self.request, "Patient account created successfully. You may now login.")
        return redirect('account_login')


class UserListView(GenericListViewMixin):
    model = User
    form_class = UserForm
    filter_class = UserFilter


class UserDetailView(GenericDetailViewMixin):
    model = User

    def get_object(self, queryset=None):
        return get_object_or_404(User, id=self.kwargs.get('pk'))


class UserCreateView(AjaxCRUDView):
    model = User
    form_class = UserForm


class UserUpdateView(AjaxCRUDView):
    model = User
    form_class = UserForm


class UserPasswordResetView(LoginRequiredMixin, View):

    def get(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        form = AdminPasswordChangeForm(user=user)
        return render(request, 'users/password_reset.html', {'form': form, 'object': user})

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        form = AdminPasswordChangeForm(data=request.POST, user=user)
        if form.is_valid():
            form.save(commit=True)
            messages.success(request, f"{user.get_full_name()}'s password changed successfully.")
        return render(request, 'users/password_reset.html', {'form': form, 'object': user})


class UserDeleteView(GenericDeleteViewMixin):
    model = User
    redirect_url = "users:user_list"


class OrganizationUpdateView(LoginRequiredMixin, UpdateView):
    template_name = "users/organization_update.html"
    context_object_name = "form"
    form_class = OrganizationProfileForm

    def get_object(self, queryset=None):
        return Organization.objects.get(owned_by=self.request.user)

    def form_valid(self, form):
        messages.success(self.request, "Organization Updated successfully.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy("users:account_update")


class PharmacyUpdateView(LoginRequiredMixin, UpdateView):
    template_name = "users/pharmacy_update.html"
    context_object_name = "form"
    form_class = PharmacyProfileForm

    def get_object(self, queryset=None):
        return Pharmacy.objects.get(user=self.request.user)

    def form_valid(self, form):
        messages.success(self.request, "Pharmacy Updated successfully.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy("users:account_update")


class UserAccountUpdateView(LoginRequiredMixin, UpdateView):
    template_name = "users/account_update.html"
    context_object_name = "form"
    form_class = UserProfileForm

    def get_object(self, queryset=None):
        return User.objects.get(id=self.request.user.id)

    def form_valid(self, form):
        messages.success(self.request, "Profile updated successfully.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy("users:account_update")


class UserPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    template_name = 'users/password_change_form.html'
    success_url = reverse_lazy('users:password_change')

    def form_valid(self, form):
        response = super().form_valid(form)
        return response


class BillerListView(GenericListViewMixin):
    model = User
    filter_class = UserFilter
    form_class = BillerCreationForm
    template_name = 'billing/biller_list.html'

    def get_queryset(self):
        biller = self.model.objects.filter(role="biller",
                                           organization_memberships__organization__owned_by=self.request.user)
        return biller


class BillerCreateView(GenericCreateViewMixin):
    model = User
    form_class = BillerCreationForm
    template_name = 'billing/biller_create.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request  # pass request into form
        return kwargs

    def get_success_url(self):
        return reverse_lazy("users:user_list")


class PatientMedicalHistoryView(DetailView):
    model = User
    template_name = 'users/patient_detail.html'
    context_object_name = 'patient'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        patient = self.get_object()

        from src.services.ehr.models import Encounter, Prescription, Allergy, Diagnosis, VitalSign, MedicalRecord, \
            MedicalRecordDocument
        from src.services.billing.models import PatientInsurance, Invoice
        # Get encounters
        context['encounters'] = Encounter.objects.filter(patient=patient).order_by('-encounter_date')
        context['recent_encounters'] = context['encounters'][:5]

        # Get prescriptions
        context['prescriptions'] = Prescription.objects.filter(patient=patient).order_by('-created_at')
        context['active_prescriptions'] = context['prescriptions'].filter(status='active')

        # Get allergies
        context['allergies'] = Allergy.objects.filter(patient=patient).order_by('-onset_date')

        # Get diagnoses
        context['diagnoses'] = Diagnosis.objects.filter(encounter__patient=patient).order_by('-created_at')
        context['recent_diagnoses'] = context['diagnoses'][:5]

        # Get vitals - need to get them through encounters
        encounters = Encounter.objects.filter(patient=patient)
        context['vitals'] = VitalSign.objects.filter(encounter__in=encounters).order_by('-recorded_at')

        # Get insurance
        context['insurances'] = PatientInsurance.objects.filter(patient=patient).order_by('-is_primary', '-valid_until')

        # Get medical records
        context['medical_records'] = MedicalRecord.objects.filter(patient=patient).order_by('-date_performed')
        context['recent_medical_records'] = context['medical_records'][:5]

        # Get medical documents
        context['medical_documents'] = MedicalRecordDocument.objects.filter(record__patient=patient).order_by(
            '-uploaded_at')

        return context
