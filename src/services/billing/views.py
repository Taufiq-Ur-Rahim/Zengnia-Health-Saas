from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.template import loader
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from src.core.forms import get_dynamic_crispy_form
from src.core.mixins import AjaxCRUDView
from src.services.billing.filters import InsuranceProviderFilter, PatientInsuranceFilter, \
    InvoiceFilter, InsuranceClaimFilter, PaymentFilter, RefundFilter, ClaimRequestFilter
from src.services.billing.forms import ProcessClaimForm, BillerCreationForm
from src.services.billing.mixins import GenericListViewMixin, GenericDeleteViewMixin, GenericDetailViewMixin, \
    GenericCreateViewMixin
from src.services.billing.models import InsuranceProvider, PatientInsurance, Invoice, InsuranceClaim, \
    Payment, Refund, ClaimRequest
import secrets
import string
from django.contrib import messages
from django.shortcuts import render, redirect

from src.services.organization.models import OrganizationMember
from src.services.users.filters import UserFilter
from src.services.users.models import User
from django.contrib.auth.mixins import LoginRequiredMixin


def generate_random_password(length=12):
    """Generate a secure random password"""
    characters = string.ascii_letters + string.digits + string.punctuation
    return ''.join(secrets.choice(characters) for _ in range(length))


# ---------------------
# Insurance Provider Views
# ---------------------
class InsuranceProviderListView(GenericListViewMixin):
    model = InsuranceProvider
    filter_class = InsuranceProviderFilter


class InsuranceProviderDetailView(GenericDetailViewMixin):
    model = InsuranceProvider


# ---------------------
# Patient Insurance Views
# ---------------------


class PatientInsuranceListView(GenericListViewMixin):
    model = PatientInsurance
    filter_class = PatientInsuranceFilter
    patient_lookup = 'patient'
    form_class = get_dynamic_crispy_form(model, exclude=['patient','is_active','is_primary'])


class PatientInsuranceCreateView(AjaxCRUDView):
    model = PatientInsurance
    form_class = get_dynamic_crispy_form(model, exclude=['patient','is_active','is_primary'])

    def post_additional_data(self, instance):
        instance.patient = self.request.user


class PatientInsuranceUpdateView(AjaxCRUDView):
    model = PatientInsurance
    form_class = get_dynamic_crispy_form(model, exclude=['patient','is_active','is_primary'])

    def post_additional_data(self, instance):
        instance.patient = self.request.user


class PatientInsuranceDeleteView(GenericDeleteViewMixin):
    model = PatientInsurance
    redirect_url = "billing:patientinsurance_list"


# ---------------------
# ClaimRequest Views
# ---------------------

class ClaimRequestListView(GenericListViewMixin):
    model = ClaimRequest
    filter_class = ClaimRequestFilter
    form_class = get_dynamic_crispy_form(
        model,
        fields=['invoice', 'insurance']
    )
    owner_lookup = 'invoice__organization__owned_by'
    patient_lookup = 'patient'
    biller_lookup = 'invoice__organization__members__user'


class ClaimRequestCreateView(AjaxCRUDView):
    model = ClaimRequest
    form_class = get_dynamic_crispy_form(
        model,
        fields=['invoice', 'insurance']
    )

    def post_additional_data(self, instance):
        instance.patient = self.request.user


class ClaimRequestActionView(LoginRequiredMixin, View):
    def get(self, request, pk):
        if self.request.user.role == "owner":
            claim = get_object_or_404(ClaimRequest, pk=pk, invoice__organization__owned_by=self.request.user)
        if self.request.user.role == "biller":
            claim = get_object_or_404(ClaimRequest, pk=pk, invoice__organization__members__user=self.request.user)
        if self.request.user.role == "patient":
            claim = get_object_or_404(ClaimRequest, pk=pk, patient=self.request.user)
        else:
            template = loader.get_template('403.html')
            return HttpResponse(template.render({}, request), status=403)
        return render(request, "billing/claimrequest_action.html", {"claim": claim})

    def post(self, request, pk):
        claim = get_object_or_404(ClaimRequest, pk=pk)

        action = request.POST.get("action")  # approve, reject, cancel

        if action == "approve":
            can_approve = claim.can_be_approved() if callable(claim.can_be_approved) else claim.can_be_approved
            if can_approve:
                claim.approve(request.user)
                messages.success(request, "Claim request approved and insurance claim created.")
                return redirect("billing:claimrequest_action", pk=claim.pk)
            else:
                messages.error(request, "This claim cannot be approved.")
                return redirect("billing:claimrequest_action", pk=claim.pk)

        elif action == "reject":
            reason = request.POST.get("rejection_reason", "other")
            notes = request.POST.get("rejection_notes", "")
            claim.reject(reason, notes)
            messages.warning(request, "Claim request rejected.")

        elif action == "cancel":
            if claim.patient == request.user:
                claim.cancel()
                messages.info(request, "Claim request cancelled.")
            else:
                messages.error(request, "You cannot cancel this claim.")

        return redirect("billing:claimrequest_action", pk=pk)


class ClaimRequestDeleteView(GenericDeleteViewMixin):
    model = ClaimRequest
    redirect_url = "billing:claimrequest_list"


# ---------------------
# Invoice Views
# ---------------------

class InvoiceListView(GenericListViewMixin):
    model = Invoice
    filter_class = InvoiceFilter
    owner_lookup = 'organization__owned_by'
    patient_lookup = 'patient'
    biller_lookup = 'organization__members__user'


class InvoiceCreateView(AjaxCRUDView):
    model = Invoice


class InvoiceUpdateView(AjaxCRUDView):
    model = Invoice


class InvoiceDeleteView(GenericDeleteViewMixin):
    model = Invoice
    redirect_url = "billing:invoice_list"


# ---------------------
# InsuranceClaim Views
# ---------------------

class InsuranceClaimListView(GenericListViewMixin):
    model = InsuranceClaim
    filter_class = InsuranceClaimFilter
    form_class = get_dynamic_crispy_form(
        model,
        fields=['invoice', 'patient_insurance', 'amount_claimed']
    )
    owner_lookup = 'invoice__organization__owned_by'
    patient_lookup = 'invoice__patient'
    biller_lookup = 'invoice__organization__members__user'


class InsuranceClaimCreateView(AjaxCRUDView):
    model = InsuranceClaim
    form_class = get_dynamic_crispy_form(
        model,
        fields=['invoice', 'patient_insurance', 'amount_claimed']
    )


class InsuranceClaimActionView(LoginRequiredMixin, View):
    template_name = 'billing/insuranceclaim_action.html'

    def get(self, request, pk):
        claim = get_object_or_404(
            InsuranceClaim.objects.select_related(
                'invoice', 'invoice__patient',
                'patient_insurance', 'patient_insurance__plan__provider'
            ),
            pk=pk
        )

        form = ProcessClaimForm(initial={
            'amount_paid': claim.amount_paid or claim.amount_claimed,
            'patient_responsibility': claim.patient_responsibility or 0,
            'status': claim.status,
            'notes': claim.notes
        })

        context = {
            'claim': claim,
            'form': form
        }
        return render(request, self.template_name, context)

    def post(self, request, pk):
        claim = get_object_or_404(InsuranceClaim, pk=pk)

        action = request.POST.get('action')

        if action == 'submit' and claim.status == 'draft':
            if claim.submit_claim(user=request.user):
                messages.success(request, f"Claim #{claim.claim_number} submitted successfully.")
            else:
                messages.error(request, "Unable to submit claim. It may already be submitted.")

        elif action == 'receive' and claim.status == 'submitted':
            claim.status = 'received'
            claim.received_date = timezone.now().date()
            claim.save()
            claim.log_action(
                'received',
                'Claim received by insurance provider',
                user=request.user
            )
            messages.success(request, f"Claim #{claim.claim_number} marked as received.")

        elif action == 'process':
            form = ProcessClaimForm(request.POST)
            if form.is_valid():
                amount_paid = form.cleaned_data['amount_paid']
                patient_responsibility = form.cleaned_data['patient_responsibility']
                status = form.cleaned_data['status']
                notes = form.cleaned_data['notes']

                if claim.process_claim(
                        amount_paid=amount_paid,
                        patient_responsibility=patient_responsibility,
                        status=status,
                        notes=notes,
                        user=request.user
                ):
                    messages.success(request, f"Claim #{claim.claim_number} processed successfully.")
                else:
                    messages.error(request, "Unable to process claim.")
            else:
                messages.error(request, "Please correct the errors below.")
                context = {'claim': claim, 'form': form}
                return render(request, self.template_name, context)

        elif action == 'appeal' and claim.status == 'denied':
            appeal_notes = request.POST.get('appeal_notes', '')
            claim.status = 'appealed'
            claim.save()
            claim.log_action(
                'appealed',
                'Claim appealed',
                details={'notes': appeal_notes},
                user=request.user
            )
            messages.success(request, f"Claim #{claim.claim_number} appealed successfully.")

        elif action == 'close' and claim.status == 'paid':
            claim.status = 'closed'
            claim.save()
            claim.log_action('closed', 'Claim closed', user=request.user)
            messages.success(request, f"Claim #{claim.claim_number} closed successfully.")

        else:
            messages.error(request, "Invalid action for current claim status.")

        return redirect('billing:insuranceclaim_detail', pk=claim.pk)


class InsuranceClaimDeleteView(GenericDeleteViewMixin):
    model = InsuranceClaim
    redirect_url = "billing:insuranceclaim_list"


# ---------------------
# Payment Views
# ---------------------

class PaymentListView(GenericListViewMixin):
    model = Payment
    filter_class = PaymentFilter
    owner_lookup = 'invoice__organization__owned_by'
    patient_lookup = 'invoice__patient'
    biller_lookup = 'invoice__organization__members__user'


class PaymentCreateView(AjaxCRUDView):
    model = Payment


class PaymentUpdateView(AjaxCRUDView):
    model = Payment


class PaymentDeleteView(GenericDeleteViewMixin):
    model = Payment
    redirect_url = "billing:payment_list"


# ---------------------
# Refund Views
# ---------------------

class RefundListView(GenericListViewMixin):
    model = Refund
    filter_class = RefundFilter
    owner_lookup = 'invoice__organization__owned_by'
    patient_lookup = 'invoice__patient'
    biller_lookup = 'invoice__organization__members__user'


class RefundCreateView(AjaxCRUDView):
    model = Refund


class RefundUpdateView(AjaxCRUDView):
    model = Refund


class RefundDeleteView(GenericDeleteViewMixin):
    model = Refund
    redirect_url = "billing:refund_list"
