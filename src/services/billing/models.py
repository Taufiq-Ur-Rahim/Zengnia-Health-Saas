from django.db import models
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver
from decimal import Decimal
import uuid

from src.core.bll import get_action_urls
from src.services.organization.models import Organization
from src.services.users.models import User


class InsuranceProvider(models.Model):
    allowed_actions = ["detail"]
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=50, unique=True, help_text="Insurance provider code for claims")
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=20)
    address = models.TextField()
    claims_address = models.TextField(blank=True, null=True, help_text="Specific address for claim submissions")
    electronic_claims_url = models.URLField(blank=True, null=True, help_text="URL for electronic claim submission")
    payer_id = models.CharField(max_length=50, blank=True, null=True, help_text="Payer ID for electronic claims")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Insurance Provider")
        verbose_name_plural = _("Insurance Providers")
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def get_display_fields(self):
        return ['name', 'payer_id', 'code', 'contact_email', 'contact_phone', 'claims_address', 'is_active']

    def get_action_urls(self, user):
        return get_action_urls(self, user, False)


class InsurancePlan(models.Model):
    allowed_actions = ["update", "delete"]

    PLAN_TYPES = [
        ('hmo', 'HMO'),
        ('ppo', 'PPO'),
        ('epo', 'EPO'),
        ('pos', 'POS'),
        ('medicare', 'Medicare'),
        ('medicaid', 'Medicaid'),
        ('other', 'Other'),
    ]

    provider = models.ForeignKey(InsuranceProvider, on_delete=models.CASCADE, related_name='plans')
    name = models.CharField(max_length=255)
    plan_type = models.CharField(max_length=20, choices=PLAN_TYPES, default='ppo')
    coverage_details = models.TextField()
    co_pay_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    co_pay_fixed = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Fixed copay amount")
    coverage_limit = models.DecimalField(max_digits=15, decimal_places=2)
    deductible = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    out_of_pocket_max = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Insurance Plan")
        verbose_name_plural = _("Insurance Plans")
        ordering = ['provider__name', 'name']

    def __str__(self):
        return f"{self.provider.name} - {self.name}"


class PatientInsurance(models.Model):
    allowed_actions = ["update", "delete"]

    RELATIONSHIP_CHOICES = [
        ('self', 'Self'),
        ('spouse', 'Spouse'),
        ('child', 'Child'),
        ('other', 'Other'),
    ]

    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='insurances')
    plan = models.ForeignKey(InsurancePlan, on_delete=models.CASCADE)
    policy_number = models.CharField(max_length=100)
    group_number = models.CharField(max_length=100, blank=True, null=True)
    relationship = models.CharField(max_length=20, choices=RELATIONSHIP_CHOICES, default='self')
    valid_from = models.DateField()
    valid_until = models.DateField(null=True, blank=True)
    is_primary = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    card_front_image = models.ImageField(upload_to='insurance_cards/front/', null=True, blank=True)
    card_back_image = models.ImageField(upload_to='insurance_cards/back/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Patient Insurance")
        verbose_name_plural = _("Patient Insurances")
        ordering = ['-is_primary', 'patient__last_name']

    def __str__(self):
        return f"{self.patient} - {self.policy_number}"

    @property
    def is_valid(self):
        if self.valid_until:
            return self.valid_until >= timezone.now().date()
        return True

    @property
    def get_display_fields(self):
        return ['patient', 'plan', 'policy_number', 'relationship', 'valid_from', 'valid_until', 'is_primary',
                'is_active']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class ClaimRequest(models.Model):
    """
    Model for patients to request insurance claims for their invoices
    """
    allowed_actions = ["delete"]

    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('approved', 'Approved for Claim'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled by Patient'),
    ]

    REJECTION_REASONS = [
        ('invalid_insurance', 'Invalid or expired insurance'),
        ('missing_info', 'Missing information'),
        ('not_covered', 'Service not covered by insurance'),
        ('duplicate', 'Duplicate request'),
        ('other', 'Other reason'),
    ]

    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='claim_requests')
    invoice = models.ForeignKey('Invoice', on_delete=models.CASCADE, related_name='claim_requests')
    insurance = models.ForeignKey(PatientInsurance, on_delete=models.CASCADE, related_name='claim_requests',
                                  verbose_name='patient_insurance')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    request_notes = models.TextField(blank=True, help_text="Additional information from patient")
    rejection_reason = models.CharField(max_length=20, choices=REJECTION_REASONS, blank=True, null=True)
    rejection_notes = models.TextField(blank=True, help_text="Detailed reason for rejection")
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='approved_claims')
    approved_date = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Claim Request")
        verbose_name_plural = _("Claim Requests")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['patient', 'status']),
            models.Index(fields=['invoice']),
        ]

    def __str__(self):
        return f"Claim Request #{self.id} - {self.patient}"

    def approve(self, user):
        """Approve the claim request and create an insurance claim"""
        if self.status == 'pending':
            self.status = 'approved'
            self.approved_by = user
            self.approved_date = timezone.now()
            self.save()

            # Create the insurance claim
            claim = InsuranceClaim.objects.create(
                invoice=self.invoice,
                patient_insurance=self.insurance,
                claim_number=InsuranceClaim.generate_claim_number(),
                amount_claimed=self.invoice.total_amount,
                status='draft'
            )
            self.insurance_claim = claim
            self.save()

            return claim
        return None

    def reject(self, reason, notes=''):
        """Reject the claim request"""
        if self.status == 'pending':
            self.status = 'rejected'
            self.rejection_reason = reason
            self.rejection_notes = notes
            self.save()

    def cancel(self):
        """Cancel the claim request (by patient)"""
        if self.status == 'pending':
            self.status = 'cancelled'
            self.save()

    @property
    def can_be_approved(self):
        """Check if the claim request can be approved"""
        return (self.status == 'pending' and
                self.insurance.is_valid and
                self.insurance.is_active)

    @property
    def get_display_fields(self):
        return [
            'patient', 'invoice', 'insurance', 'status',
            'created_at', 'approved_date'
        ]

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class InsuranceClaim(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('received', 'Received by Payer'),
        ('processing', 'Processing'),
        ('additional_info', 'Additional Info Required'),
        ('paid', 'Paid'),
        ('denied', 'Denied'),
        ('appealed', 'Appealed'),
        ('closed', 'Closed'),
    ]

    invoice = models.ForeignKey("Invoice", on_delete=models.CASCADE, related_name='claims')
    patient_insurance = models.ForeignKey("PatientInsurance", on_delete=models.CASCADE)
    claim_number = models.CharField(max_length=50, unique=True)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    submitted_date = models.DateField(null=True, blank=True)
    received_date = models.DateField(null=True, blank=True)
    processed_date = models.DateField(null=True, blank=True)

    amount_claimed = models.DecimalField(max_digits=12, decimal_places=2)
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    patient_responsibility = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    rejection_reason = models.TextField(blank=True)
    notes = models.TextField(blank=True)

    # 🚀 New unified history field
    history = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    allowed_actions = ["detail", "delete"]

    class Meta:
        verbose_name = _("Insurance Claim")
        verbose_name_plural = _("Insurance Claims")
        ordering = ['-submitted_date']

    def __str__(self):
        return f"Claim #{self.claim_number}"

    @property
    def get_display_fields(self):
        return [
            'patient_insurance', 'invoice', 'claim_number', 'status',
            'created_at'
        ]

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)

    @classmethod
    def generate_claim_number(cls):
        date_str = timezone.now().strftime('%Y%m%d')
        last_claim = cls.objects.filter(claim_number__startswith=f"CLM{date_str}") \
            .order_by('claim_number').last()
        if last_claim:
            last_num = int(last_claim.claim_number[-4:])
            new_num = last_num + 1
        else:
            new_num = 1
        return f"CLM{date_str}{new_num:04d}"

    # 🔥 Add unified logging inside the model
    def log_action(self, action, description, details=None, user=None):
        entry = {
            "action": action,
            "description": description,
            "details": details or {},
            "performed_by": user.id if user else None,
            "timestamp": timezone.now().isoformat(),
        }
        self.history.append(entry)
        self.save(update_fields=["history", "updated_at"])

    def submit_claim(self, user=None):
        if self.status == 'draft':
            self.status = 'submitted'
            self.submitted_date = timezone.now().date()
            self.save()
            self.log_action("submitted", "Claim submitted to insurance", user=user)
            return True
        return False

    def process_claim(self, amount_paid, patient_responsibility, status='paid', notes='', user=None):
        self.amount_paid = amount_paid
        self.patient_responsibility = patient_responsibility
        self.status = status
        self.processed_date = timezone.now().date()
        self.notes = notes
        self.save()

        action = 'paid' if status == 'paid' else 'processed'
        self.log_action(
            action,
            f"Claim processed: {status}, Amount paid: {amount_paid}",
            details={
                'amount_paid': float(amount_paid),
                'patient_responsibility': float(patient_responsibility),
                'status': status,
                'notes': notes
            },
            user=user
        )
        return True

    def save(self, *args, **kwargs):
        if not self.claim_number:
            self.claim_number = self.generate_claim_number()
        super().save(*args, **kwargs)


class Invoice(models.Model):
    """
    Core billing invoice that can reference external services by ID
    """
    allowed_actions = ["update", "delete"]

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('unpaid', 'Unpaid'),
        ('partially_paid', 'Partially Paid'),
        ('paid', 'Paid'),
        ('cancelled', 'Cancelled'),
        ('refunded', 'Refunded'),
    ]

    SERVICE_TYPES = [
        ('1', 'Doctor Consultation'),
        ('2', 'Medicine Purchase'),
        ('3', 'Pharmacist Consultation'),
        ('4', 'Other'),
    ]

    # Core fields
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='organization_invoices')
    invoice_number = models.CharField(max_length=50, unique=True)
    patient = models.ForeignKey(User, on_delete=models.CASCADE)
    date_issued = models.DateField(auto_now_add=True)
    due_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    service_type = models.CharField(max_length=20, choices=SERVICE_TYPES, blank=True, null=True)

    # Reference IDs (no foreign keys)
    prescription_order_id = models.CharField(max_length=50, blank=True, null=True)
    pharmacist_consultation_id = models.CharField(max_length=50, blank=True, null=True)
    doctor_consultation_id = models.CharField(max_length=50, blank=True, null=True)

    # Financial fields
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tax = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Invoice")
        verbose_name_plural = _("Invoices")
        ordering = ['-date_issued']
        indexes = [
            models.Index(fields=['invoice_number']),
            models.Index(fields=['patient', 'status']),
        ]

    def __str__(self):
        return f"Invoice #{self.invoice_number} - {self.patient}"

    def generate_invoice_number(self):
        """Generate unique invoice number"""
        if not self.invoice_number:
            date_str = timezone.now().strftime('%Y%m%d')
            last_invoice = Invoice.objects.filter(
                invoice_number__startswith=f"INV{date_str}"
            ).order_by('invoice_number').last()

            if last_invoice:
                last_num = int(last_invoice.invoice_number[-4:])
                new_num = last_num + 1
            else:
                new_num = 1

            self.invoice_number = f"INV{date_str}{new_num:04d}"

    @property
    def get_display_fields(self):
        return [
            'invoice_number', 'patient', 'date_issued', 'status',
            'service_type', 'total_amount'
        ]

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class InvoiceItem(models.Model):
    allowed_actions = ["update", "delete"]

    ITEM_TYPES = [
        ('service', 'Service'),
        ('product', 'Product'),
        ('adjustment', 'Adjustment'),
    ]

    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='items')
    item_type = models.CharField(max_length=20, choices=ITEM_TYPES)
    description = models.TextField()
    medical_code = models.ForeignKey('ehr.MedicalCode', on_delete=models.SET_NULL,
                                     null=True, blank=True, related_name='invoice_items')
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Invoice Item")
        verbose_name_plural = _("Invoice Items")

    def __str__(self):
        return f"{self.description[:50]}"

    def save(self, *args, **kwargs):
        self.total_price = self.quantity * self.unit_price
        super().save(*args, **kwargs)

        # Update parent invoice total
        if self.invoice:
            self.invoice.subtotal = sum(item.total_price for item in self.invoice.items.all())
            self.invoice.total_amount = self.invoice.subtotal + self.invoice.tax - self.invoice.discount
            self.invoice.save()

    @property
    def get_display_fields(self):
        return ['item_type', 'description', 'quantity', 'unit_price', 'total_price']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class Payment(models.Model):
    allowed_actions = ["update", "delete"]

    PAYMENT_METHODS = [
        ('cash', 'Cash'),
        ('check', 'Check'),
        ('credit_card', 'Credit Card'),
        ('debit_card', 'Debit Card'),
        ('bank_transfer', 'Bank Transfer'),
        ('insurance', 'Insurance'),
        ('online', 'Online Payment'),
    ]

    PAYMENT_SOURCES = [
        ('1', 'Doctor Consultation'),
        ('2', 'Medicine Purchase'),
        ('3', 'Pharmacist Consultation'),
    ]

    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_date = models.DateField(default=timezone.now)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    payment_source = models.CharField(max_length=20, choices=PAYMENT_SOURCES, default='patient')
    transaction_id = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Payment")
        verbose_name_plural = _("Payments")
        ordering = ['-payment_date']

    def __str__(self):
        return f"Payment #{self.id} - ${self.amount}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        # Update invoice payment status
        if self.invoice:
            total_paid = sum(payment.amount for payment in self.invoice.payments.all())
            self.invoice.amount_paid = total_paid
            self.invoice.save()

    @property
    def get_display_fields(self):
        return ['invoice', 'amount', 'payment_date', 'payment_method', 'payment_source', 'transaction_id']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class Refund(models.Model):
    allowed_actions = ["update", "delete"]

    STATUS_CHOICES = [
        ('requested', 'Requested'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('processed', 'Processed'),
    ]

    PAYMENT_METHODS = [
        ('cash', 'Cash'),
        ('check', 'Check'),
        ('credit_card', 'Credit Card'),
        ('debit_card', 'Debit Card'),
        ('bank_transfer', 'Bank Transfer'),
    ]

    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='refunds')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='requested')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    payment_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Refund")
        verbose_name_plural = _("Refunds")
        ordering = ['-created_at']

    def __str__(self):
        return f"Refund #{self.id}"

    @property
    def get_display_fields(self):
        return ['invoice', 'amount', 'status', 'payment_method', 'processed_date']

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)
