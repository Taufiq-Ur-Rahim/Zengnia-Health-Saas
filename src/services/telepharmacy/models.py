import uuid

from cities_light.models import Country, Region, City
from django.core.exceptions import ValidationError
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from decimal import Decimal

from django.utils import timezone
from django_resized import ResizedImageField
from model_utils import FieldTracker
from smart_selects.db_fields import ChainedForeignKey

from src.core.bll import get_action_urls
from src.services.digital_signature.models import SignatureAuditLog
from src.services.users.models import User

# models.py
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone


class Pharmacy(models.Model):
    """Main entity representing a pharmacy business"""
    PHARMACY_TYPES = (
        ('independent', 'Independent'),
        ('chain', 'Chain'),
        ('hospital', 'Hospital'),
    )

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='pharmacy')
    thumbnail_image = ResizedImageField(
        upload_to='Pharmacy/images/logo', null=True, blank=True, size=[250, 250], quality=75, force_format='PNG',
        help_text='size of logo must be 250*250 and format must be png image file', crop=['middle', 'center']
    )
    name = models.CharField(max_length=255)
    country = models.ForeignKey(Country, on_delete=models.SET_NULL, null=True)
    state = ChainedForeignKey(
        Region,
        chained_field="country",
        chained_model_field="country",
        show_all=False,
        auto_choose=True,
        sort=True,
        null=True,
        blank=True,
        on_delete=models.SET_NULL
    )
    city = ChainedForeignKey(
        City,
        chained_field="state",
        chained_model_field="region",
        show_all=False,
        auto_choose=True,
        sort=True,
        null=True,
        blank=True,
        on_delete=models.SET_NULL
    )

    address = models.TextField()
    phone = models.CharField(max_length=20)
    license_number = models.CharField(max_length=100, null=True, blank=False)
    pharmacy_type = models.CharField(max_length=20, choices=PHARMACY_TYPES)
    is_active = models.BooleanField(default=True)
    timezone = models.CharField(max_length=50, default='UTC')

    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Pharmacy"
        verbose_name_plural = "Pharmacies"

    def __str__(self):
        return self.name

    @property
    def check_is_completed(self):
        """
        Check if pharmacy profile is complete.
        Pharmacy is considered complete if all required fields are filled
        and timings are added for at least 2 days.
        """
        required_fields = [
            self.name,
            self.license_number,
            self.pharmacy_type,
        ]
        fields_filled = all(bool(field) for field in required_fields)
        # Only check timings if the object is saved (has pk)
        timings_completed = False
        if self.pk:
            timings_completed = self.timings.count() >= 1

        completed = fields_filled and timings_completed
        # Avoid recursive save until the object has a pk
        if self.pk and self.is_completed != completed:
            self.is_completed = completed
            super().save(update_fields=["is_completed"])
        return completed

    def save(self, *args, **kwargs):
        # Only set is_completed after initial save (when pk exists)
        if self.pk:
            self.is_completed = self.check_is_completed
        super().save(*args, **kwargs)

class PharmacyTiming(models.Model):
    """Model to store pharmacy's operational timing"""
    DAYS_OF_WEEK = (
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
        (6, 'Sunday'),
    )

    pharmacy = models.ForeignKey(Pharmacy, on_delete=models.CASCADE, related_name='timings')
    day_of_week = models.IntegerField(choices=DAYS_OF_WEEK)
    open_time = models.TimeField()
    close_time = models.TimeField()
    is_closed = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Pharmacy Timing"
        verbose_name_plural = "Pharmacy Timings"
        unique_together = ['pharmacy', 'day_of_week']
        ordering = ['day_of_week']

    def __str__(self):
        if self.is_closed:
            return f"{self.get_day_of_week_display()}: Closed"
        return f"{self.get_day_of_week_display()}: {self.open_time} - {self.close_time}"

    def clean(self):
        if not self.is_closed and self.open_time >= self.close_time:
            raise ValidationError("Close time must be after open time")


class Pharmacist(models.Model):
    """Individual pharmacists working at a pharmacy"""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='pharmacist_profile')
    pharmacy = models.ForeignKey(Pharmacy, on_delete=models.CASCADE, related_name='pharmacists')
    license_number = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    appointment_fee = models.PositiveIntegerField(default=30, help_text="Appointment Fee")
    appointment_duration = models.PositiveIntegerField(default=30, help_text="Duration in minutes")
    buffer_time = models.PositiveIntegerField(default=10, help_text="Buffer time between appointments in minutes")

    created_at = models.DateTimeField(auto_now_add=True)

    allowed_actions = ["detail"]

    class Meta:
        verbose_name = "Pharmacist"
        verbose_name_plural = "Pharmacists"

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.pharmacy.name}"

    @property
    def get_display_fields(self):
        return ['profile_image', 'email', 'license_number', 'appointment_duration', 'buffer_time',
                'is_active', ]

    def get_action_urls(self, user):
        return get_action_urls(self, user, False)


class PharmacistAvailability(models.Model):
    """Model to store pharmacist's regular availability"""
    pharmacist = models.ForeignKey(Pharmacist, on_delete=models.CASCADE, related_name='availabilities')
    day_of_week = models.IntegerField(choices=PharmacyTiming.DAYS_OF_WEEK)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_available = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Pharmacist Availability"
        verbose_name_plural = "Pharmacist Availabilities"
        unique_together = ['pharmacist', 'day_of_week']
        ordering = ['day_of_week', 'start_time']

    def __str__(self):
        status = "Available" if self.is_available else "Unavailable"
        return f"{self.pharmacist.user.get_full_name()} - {self.get_day_of_week_display()}: {self.start_time}-{self.end_time} ({status})"


class PharmacistTimeSlot(models.Model):
    """Model to store generated time slots for pharmacists"""
    SLOT_STATUS = (
        ('available', 'Available'),
        ('booked', 'Booked'),
        ('blocked', 'Blocked'),
    )

    pharmacist = models.ForeignKey(Pharmacist, on_delete=models.CASCADE, related_name='time_slots')
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    status = models.CharField(max_length=10, choices=SLOT_STATUS, default='available')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Pharmacist Time Slot"
        verbose_name_plural = "Pharmacist Time Slots"
        ordering = ['start_datetime']
        indexes = [
            models.Index(fields=['pharmacist', 'start_datetime', 'status']),
        ]

    def __str__(self):
        return f"{self.pharmacist.user.get_full_name()} - {self.start_datetime} to {self.end_datetime} ({self.status})"

    def clean(self):
        if self.end_datetime <= self.start_datetime:
            raise ValidationError("End datetime must be after start datetime")

    def is_available(self):
        return self.status == 'available' and self.is_active and self.start_datetime > timezone.now()


class PharmacistBreak(models.Model):
    """Model to store pharmacist's break times"""
    pharmacist = models.ForeignKey(Pharmacist, on_delete=models.CASCADE, related_name='breaks')
    start_time = models.TimeField()
    end_time = models.TimeField()
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name = "Pharmacist Break"
        verbose_name_plural = "Pharmacist Breaks"
        ordering = ['start_time']

    def __str__(self):
        return f"Break: {self.start_time} - {self.end_time} - {self.pharmacist.user.get_full_name()}"


class PharmacistHoliday(models.Model):
    """Model to store pharmacist's holidays"""
    pharmacist = models.ForeignKey(Pharmacist, on_delete=models.CASCADE, related_name='holidays')
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.CharField(max_length=255)

    class Meta:
        verbose_name = "Pharmacist Holiday"
        verbose_name_plural = "Pharmacist Holidays"
        ordering = ['start_date']

    def __str__(self):
        return f"Holiday: {self.start_date} to {self.end_date} - {self.pharmacist.user.get_full_name()}"


class DrugCategory(models.Model):
    """Category for organizing drugs (e.g., Antibiotics, Pain Relievers, Cardiovascular)"""
    pharmacy = models.ForeignKey(Pharmacy, on_delete=models.CASCADE)
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    parent_category = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True,
                                        related_name='subcategories')
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Drug Category"
        verbose_name_plural = "Drug Categories"
        ordering = ['name']

    def __str__(self):
        return self.name

    allowed_actions = ["update", "delete"]

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return [
            'pharmacy', 'name', 'description', 'parent_category',
            'is_active', 'created_at'
        ]

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class DrugInventory(models.Model):
    """Track drug stock levels with essential fields"""
    STORAGE_CONDITIONS = (
        ('room_temp', 'Room Temperature'),
        ('refrigerated', 'Refrigerated'),
        ('frozen', 'Frozen'),
    )

    pharmacy = models.ForeignKey(Pharmacy, on_delete=models.CASCADE, related_name='inventory_items')
    drug = models.ForeignKey('ehr.MedicalCode', on_delete=models.PROTECT,
                             limit_choices_to={'code_type__in': ['ndc', 'rxnorm']},
                             help_text="Medical Code (ndc,rxnorm)")
    thumbnail_image = models.ImageField(upload_to='drugs/thumbnail-images/', null=True, blank=True)
    drug_name = models.CharField(max_length=255, help_text="Common name of the drug")

    # Categorization
    category = models.ForeignKey(DrugCategory, on_delete=models.PROTECT, related_name='drugs')
    manufacturer = models.CharField(max_length=150, null=True, blank=False)
    supplier = models.CharField(max_length=200, null=True, blank=True)

    # Inventory Management
    current_stock = models.PositiveIntegerField(default=0, validators=[MinValueValidator(0)])
    reorder_level = models.PositiveIntegerField(default=10, validators=[MinValueValidator(1)])
    cost_per_unit = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    selling_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])

    # Storage & Expiry
    storage_condition = models.CharField(max_length=20, choices=STORAGE_CONDITIONS, default='room_temp')
    bar_code = models.CharField(max_length=250, null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    lot_number = models.CharField(max_length=100, blank=True)

    # Status
    is_active = models.BooleanField(default=True)

    last_updated = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    allowed_actions = ["update", "delete"]

    class Meta:
        verbose_name = "Drug Inventory"
        verbose_name_plural = "Drug Inventory"
        unique_together = ['pharmacy', 'drug', 'lot_number']
        ordering = ['drug__description']

    def __str__(self):
        return f"{self.drug.description} - {self.pharmacy.name}"

    @property
    def is_low_stock(self):
        return self.current_stock <= self.reorder_level

    @property
    def is_expired(self):
        if self.expiry_date:
            from django.utils import timezone
            return self.expiry_date < timezone.now().date()
        return False

    @property
    def total_value(self):
        return self.current_stock * self.cost_per_unit

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return [
            'thumbnail_image', 'drug_name', 'category', 'manufacturer', 'supplier', 'current_stock',
            'reorder_level', 'cost_per_unit', 'selling_price', 'storage_condition',
            'bar_code', 'expiry_date', 'lot_number', 'is_active',
            'requires_prescription', 'last_updated'
        ]

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class PrescriptionRequest(models.Model):
    """Model for doctors to request prescriptions that pharmacies can review and process"""

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("processing", "Processing"),
        ("partial", "Partially Fulfilled"),
        ("fulfilled", "Fully Fulfilled"),
        ("rejected", "Rejected"),
        ('draft', 'Draft')
    ]
    PRIORITY_CHOICES = (
        ('routine', 'Routine'),
        ('urgent', 'Urgent'),
        ('stat', 'STAT'),
    )
    encounter = models.ForeignKey(
        'ehr.Encounter',
        on_delete=models.CASCADE,
        related_name='pharmacy_prescriptions',
        null=True,
        blank=True
    )

    # Pharmacy assignment
    pharmacy = models.ForeignKey(Pharmacy, on_delete=models.CASCADE, related_name='prescription_requests')

    # Status and processing
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='routine')

    tracker = FieldTracker()  # Add this line

    # Signature verification fields
    # signature_verified = models.BooleanField(default=False)
    # signature_verification_date = models.DateTimeField(null=True, blank=True)
    verification_pharmacist = models.ForeignKey(
        'Pharmacist',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_prescriptions'
    )
    # verification_notes = models.TextField(null=True, blank=True)

    # Review information
    reviewed_by = models.ForeignKey(Pharmacist, on_delete=models.SET_NULL, null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(null=True, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    allowed_actions = ["detail"]

    class Meta:
        verbose_name = "Prescription Request"
        verbose_name_plural = "Prescription Requests"

    def __str__(self):
        return f"Request #{self.id}  - {self.get_status_display()}"

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return [
            'pharmacy', 'status', 'priority',
            'reviewed_by', 'reviewed_at', 'review_notes', 'requested_at', 'updated_at'
        ]

    def get_action_urls(self, user):
        return get_action_urls(self, user, False)


class PrescriptionRequestItem(models.Model):
    """Extended prescription model for pharmacy processing"""
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('available', 'Available'),
        ('unavailable', 'Unavailable'),
        ('substituted', 'Substituted'),
    )

    PRIORITY_CHOICES = (
        ('routine', 'Routine'),
        ('urgent', 'Urgent'),
        ('stat', 'STAT'),
    )
    request = models.ForeignKey(
        'PrescriptionRequest',
        on_delete=models.CASCADE,
        related_name='items'
    )
    prescription = models.ForeignKey('ehr.Prescription', on_delete=models.CASCADE)

    # Processing Details
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='routine')

    reviewed_by = models.ForeignKey('Pharmacist', on_delete=models.SET_NULL, null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Prescription Request Item"
        verbose_name_plural = "Prescription Request Items"

    def __str__(self):
        return f"{self.prescription} - {self.get_status_display()}"

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return [
            'original_prescription', 'pharmacy', 'assigned_pharmacist', 'status',
            'priority', 'received_at', 'status_changed_at', 'ready_at', 'dispensed_at',
            'insurance_coverage', 'patient_copay', 'total_amount', 'requires_counseling',
            'counseling_completed'
        ]

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class PrescriptionOrder(models.Model):
    """Main prescription order model for fulfillment"""
    ORDER_STATUS = (
        ('received', 'Order Received'),
        ('processing', 'Processing'),
        ('verified', 'Pharmacist Verified'),
        ('packaging', 'Packaging'),
        ('dispensed', 'Dispensed'),
        ('ready_pickup', 'Ready for Pickup'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
        ('on_hold', 'On Hold'),
    )

    PAYMENT_STATUS = (
        ('pending', 'Payment Pending'),
        ('partial', 'Partially Paid'),
        ('paid', 'Fully Paid'),
        ('refunded', 'Refunded'),
        ('failed', 'Payment Failed'),
    )

    ORDER_TYPE = (
        ('pickup', 'Store Pickup'),
        ('delivery', 'Home Delivery'),
    )
    REQUEST_TYPE = (
        ('new', 'New Prescription'),
        ('refill', 'Refill Request'),
    )

    # Order identification
    order_number = models.CharField(max_length=20, unique=True, editable=False)

    prescription_request = models.OneToOneField(
        PrescriptionRequest,
        on_delete=models.CASCADE,
        related_name='prescription_order'
    )
    pharmacy = models.ForeignKey(Pharmacy, on_delete=models.CASCADE, related_name='prescription_orders')

    # Order details
    order_type = models.CharField(max_length=10, choices=ORDER_TYPE, default='pickup')
    status = models.CharField(max_length=15, choices=ORDER_STATUS, default='received')
    priority = models.CharField(max_length=10, choices=PrescriptionRequest.PRIORITY_CHOICES, default='routine')
    request_type = models.CharField(max_length=10, choices=REQUEST_TYPE, default='new')  # 👈 New field

    # Payment information
    payment_status = models.CharField(max_length=10, choices=PAYMENT_STATUS, default='pending')
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    shipment_charges = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Fulfillment tracking

    verified_by = models.ForeignKey(
        Pharmacist,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_prescription_orders'
    )
    verified_at = models.DateTimeField(null=True, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    dispensed_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    allowed_actions = ["detail"]

    class Meta:
        verbose_name = "Prescription Order"
        verbose_name_plural = "Prescription Orders"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'pharmacy']),
            models.Index(fields=['order_number']),
            models.Index(fields=['prescription_request']),
        ]

    def __str__(self):
        return f"Prescription Order #{self.order_number}"

    def save(self, *args, **kwargs):
        if not self.order_number:
            # Generate unique order number
            date_str = timezone.now().strftime('%Y%m%d')
            last_order = PrescriptionOrder.objects.filter(
                order_number__startswith=f"PO{date_str}"
            ).order_by('order_number').last()

            if last_order:
                last_num = int(last_order.order_number[-4:])
                new_num = last_num + 1
            else:
                new_num = 1

            self.order_number = f"PO{date_str}{new_num:04d}"

        super().save(*args, **kwargs)

    @property
    def is_verified(self):
        return self.status in ['verified', 'packaging', 'dispensed', 'ready_pickup', 'shipped', 'delivered']

    @property
    def is_completed(self):
        return self.status in ['delivered', 'ready_pickup'] and self.payment_status == 'paid'

    @property
    def can_be_cancelled(self):
        return self.status not in ['dispensed', 'shipped', 'delivered', 'cancelled']

    @property
    def get_display_fields(self):
        return [
            'order_number', 'prescription_request', 'order_type',
            'status', 'priority', 'payment_status', 'subtotal', 'tax_amount',
            'discount_amount', 'total_amount', 'completed_at'
        ]

    def get_action_urls(self, user):
        return get_action_urls(self, user, False)

    def get_shipment(self):
        result, created = PrescriptionShipment.objects.get_or_create(order=self)
        return result


class PrescriptionOrderItem(models.Model):
    """Individual items within a prescription order"""
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('verified', 'Verified'),
        ('substituted', 'Substituted'),
        ('not_available', 'Not Available'),
        ('dispensed', 'Dispensed'),
    )

    order = models.ForeignKey(PrescriptionOrder, on_delete=models.CASCADE, related_name='items')
    prescription_item = models.ForeignKey(
        PrescriptionRequestItem,
        on_delete=models.CASCADE,
        related_name='prescription_order_items'
    )
    drug = models.ForeignKey(DrugInventory, on_delete=models.PROTECT, related_name='prescription_order_items')

    # Quantity and pricing
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    total_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])

    # Status and substitutions
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending')

    # Verification
    verified_by = models.ForeignKey(Pharmacist, on_delete=models.SET_NULL, null=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Prescription Order Item"
        verbose_name_plural = "Prescription Order Items"
        unique_together = ['order', 'prescription_item']

    def __str__(self):
        return f"{self.drug.drug_name} x{self.quantity} - {self.order.order_number}"

    def save(self, *args, **kwargs):
        # Calculate total price before saving
        self.total_price = self.quantity * self.unit_price
        super().save(*args, **kwargs)

        # Update order totals
        self._update_order_totals()

    def delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
        # Update order totals after deletion
        self._update_order_totals()

    def _update_order_totals(self):
        """Update the order's subtotal and total amounts"""
        order = self.order
        items = order.items.all()

        order.subtotal = sum(item.total_price for item in items)
        order.total_amount = order.subtotal + order.tax_amount - order.discount_amount
        order.save()

    @property
    def is_available(self):
        return self.drug.current_stock >= self.quantity and not self.drug.is_expired

    @property
    def get_display_fields(self):
        return [
            'order', 'prescription_item', 'drug', 'quantity', 'unit_price',
            'total_price', 'status', 'substitution_notes', 'substituted_drug',
            'verified_by', 'verified_at', 'created_at'
        ]

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


class PrescriptionRefillRequest(models.Model):
    """Refill request made by patient for prescription items"""

    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('processing', 'Processing'),
        ('fulfilled', 'Fulfilled'),
    )

    REQUEST_TYPE = (
        ('all_items', 'All Items'),
        ('selected_items', 'Selected Items'),
    )

    # Reference to original prescription order
    order = models.ForeignKey(
        PrescriptionOrder,
        on_delete=models.CASCADE,
        related_name='refill_requests'
    )

    # Request details
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='refill_requests'
    )
    request_type = models.CharField(max_length=15, choices=REQUEST_TYPE, default='all_items')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # Refill count management
    requested_refill_count = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        help_text="Number of refills requested"
    )
    approved_refill_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of refills approved by pharmacist"
    )
    remaining_refills = models.PositiveIntegerField(
        default=0,
        help_text="Number of refills remaining after this request is processed"
    )

    # Pharmacy processing
    pharmacy = models.ForeignKey(Pharmacy, on_delete=models.CASCADE, related_name='refill_requests')
    processed_by = models.ForeignKey(
        Pharmacist,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='processed_refills'
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    allowed_actions = [""]

    class Meta:
        verbose_name = "Prescription Refill Request"
        verbose_name_plural = "Prescription Refill Requests"
        ordering = ['-created_at']

    def __str__(self):
        return f"Refill Request #{self.id} for Order #{self.order.order_number}"

    def save(self, *args, **kwargs):
        # Auto-assign pharmacy from original order
        if not self.pharmacy_id and self.order_id:
            self.pharmacy = self.order.pharmacy

        # Set initial remaining refills if this is a new request
        if not self.pk and self.remaining_refills == 0:
            self.remaining_refills = self.requested_refill_count

        super().save(*args, **kwargs)

    @property
    def is_approved(self):
        return self.status == 'approved'

    @property
    def is_fulfilled(self):
        return self.status == 'fulfilled'

    @property
    def has_remaining_refills(self):
        return self.remaining_refills > 0

    def approve(self, pharmacist, approved_count=None):
        """Approve the refill request"""
        if not self.status == 'pending':
            raise ValidationError("Only pending requests can be approved")

        if approved_count is None:
            approved_count = self.requested_refill_count

        # Validate approved count doesn't exceed requested count
        if approved_count > self.requested_refill_count:
            raise ValidationError("Approved count cannot exceed requested count")

        self.status = 'approved'
        self.approved_refill_count = approved_count
        self.remaining_refills = approved_count
        self.processed_by = pharmacist
        self.processed_at = timezone.now()
        self.save()

        # Create the first refill order
        self.create_refill_order()

        return True

    def reject(self, pharmacist, reason):
        """Reject the refill request"""
        self.status = 'rejected'
        self.processed_by = pharmacist
        self.processed_at = timezone.now()
        self.save()
        return True

    def create_refill_order(self):
        """Create a new prescription order for the current refill"""
        if not self.is_approved or self.remaining_refills < 1:
            raise ValidationError("Cannot create order - no approved refills remaining")

        # Calculate which refill number this is
        refill_number = self.approved_refill_count - self.remaining_refills + 1

        # Create the new prescription order
        refill_order = PrescriptionOrder.objects.create(
            prescription_request=self.order.prescription_request,
            pharmacy=self.pharmacy,
            order_type=self.order.order_type,
            status='received',
            priority=self.order.priority,
            request_type='refill',
            payment_status='pending',
        )

        # Determine which items to copy based on request type
        if self.request_type == 'all_items':
            # Copy all items from original order
            items_to_copy = self.order.items.all()
        else:
            # Copy only selected items from refill request
            items_to_copy = PrescriptionOrderItem.objects.filter(
                id__in=self.items.values_list('order_item_id', flat=True)
            )

        # Copy the items to the new refill order
        for original_item in items_to_copy:
            # Use the quantity from refill request if specified for individual items
            if self.request_type == 'selected_items':
                refill_item = self.items.filter(order_item=original_item).first()
                quantity = refill_item.quantity if refill_item else original_item.quantity
            else:
                quantity = original_item.quantity

            PrescriptionOrderItem.objects.create(
                order=refill_order,
                prescription_item=original_item.prescription_item,
                drug=original_item.drug,
                quantity=quantity,
                unit_price=original_item.unit_price,
                total_price=quantity * original_item.unit_price,
                status='pending'
            )

        # Create refill order link
        RefillOrderLink.objects.create(
            refill_request=self,
            refill_order=refill_order,
            refill_number=refill_number
        )

        # Decrement remaining refills
        self.remaining_refills -= 1
        self.save()

        return refill_order

    def mark_as_fulfilled(self):
        """Mark this specific refill instance as fulfilled"""
        if not self.is_approved:
            raise ValidationError("Only approved requests can be marked as fulfilled")

        self.status = 'fulfilled'
        self.save()

    def get_action_urls(self, user):
        return get_action_urls(self, user, False)


class RefillRequestItem(models.Model):
    """Individual items selected for refill when not requesting all items"""
    refill_request = models.ForeignKey(
        PrescriptionRefillRequest,
        on_delete=models.CASCADE,
        related_name="items"
    )
    order_item = models.ForeignKey(
        PrescriptionOrderItem,
        on_delete=models.CASCADE,
        related_name="refill_requests"
    )
    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        default=1,
        help_text="Quantity to refill"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Refill Request Item"
        verbose_name_plural = "Refill Request Items"
        unique_together = ['refill_request', 'order_item']

    def __str__(self):
        return f"Refill for {self.order_item.drug.drug_name} x{self.quantity}"


class RefillOrderLink(models.Model):
    """Links refill requests to the prescription orders created for them"""
    refill_request = models.ForeignKey(
        PrescriptionRefillRequest,
        on_delete=models.CASCADE,
        related_name='refill_orders'
    )
    refill_order = models.ForeignKey(
        PrescriptionOrder,
        on_delete=models.CASCADE,
        related_name='refill_source'
    )
    refill_number = models.PositiveIntegerField(
        default=1,
        help_text="Which refill instance this represents (1st, 2nd, etc.)"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Refill Order Link"
        verbose_name_plural = "Refill Order Links"
        unique_together = ['refill_request', 'refill_number']

    def __str__(self):
        return f"Refill #{self.refill_number} for Request #{self.refill_request.id}"


class BillingTransaction(models.Model):
    """Financial transactions for prescriptions"""
    PAYMENT_METHODS = (
        ('insurance', 'Insurance'),
        ('cash', 'Cash'),
        ('card', 'Credit/Debit Card'),
        ('hsa', 'HSA/FSA'),
        ('online', 'Online Payment'),
    )

    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    )

    order = models.ForeignKey(PrescriptionOrder, on_delete=models.CASCADE, related_name='transactions')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    insurance_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    patient_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=10, choices=PAYMENT_METHODS)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending')
    transaction_id = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    allowed_actions = [""]

    class Meta:
        verbose_name = "Billing Transaction"
        verbose_name_plural = "Billing Transactions"
        ordering = ['-created_at']

    def __str__(self):
        return f"Transaction #{self.id} - ${self.amount}"

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return [
            'prescription', 'amount', 'insurance_amount', 'patient_amount',
            'payment_method', 'status', 'transaction_id', 'notes',
            'created_at', 'processed_at'
        ]

    def get_action_urls(self, user):
        return get_action_urls(self, user, False)


class PrescriptionShipment(models.Model):
    """Shipment tracking for prescription orders"""
    SHIPPING_METHODS = (
        ('standard', 'Standard Shipping'),
        ('express', 'Express Shipping'),
        ('overnight', 'Overnight Shipping'),
        ('priority', 'Priority Mail'),
        ('courier', 'Courier Service'),
    )

    SHIPMENT_STATUS_CHOICE = [
        ('not-ready', 'Not Ready'),
        ('pending', 'Pending'),
        ('in_transit', 'In Transit'),
        ('out_for_delivery', 'Out for Delivery'),
        ('delivered', 'Delivered'),
        ('returned', 'Returned'),
        ('completed', 'Completed'),
    ]

    order = models.OneToOneField(PrescriptionOrder, on_delete=models.CASCADE, related_name='shipment')
    shipping_method = models.CharField(max_length=15, choices=SHIPPING_METHODS, default='standard')

    provider = models.CharField(max_length=250, null=True, blank=False)

    tracking_id = models.CharField(max_length=250, null=True, blank=True)
    tracking_url = models.URLField(null=True, blank=True)
    tracking_number = models.CharField(max_length=250, null=True, blank=True)  # to be removed

    description = models.TextField(default="*", null=True, blank=False)
    shipment_status = models.CharField(
        choices=SHIPMENT_STATUS_CHOICE, max_length=20, default=SHIPMENT_STATUS_CHOICE[0][0]
    )
    estimated_delivery = models.DateTimeField(null=True, blank=True)
    reached_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    allowed_actions = [""]

    class Meta:
        verbose_name = "Prescription Shipment"
        verbose_name_plural = "Prescription Shipments"
        ordering = ['-created_at']

    def __str__(self):
        return f"Shipment #{self.tracking_number} for Order #{self.order.order_number}"

    @property
    def get_display_fields(self):
        return [
            'order', 'shipping_method', 'provider', 'tracking_id', 'shipment_status',
            'tracking_number', 'estimated_delivery', 'estimated_delivery', 'reached_at'
        ]

    def get_action_urls(self, user):
        return get_action_urls(self, user, False)
