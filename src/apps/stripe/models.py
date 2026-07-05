from datetime import datetime, timedelta

import stripe
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.utils import timezone

from src.core.bll import get_action_urls


def get_connect_account_id(external_account_id):
    external_accounts = ExternalAccount.objects.filter(id=external_account_id)
    if external_accounts:
        return external_accounts[0].account_id
    return None


def get_user(connect_account_id):
    from src.services.finance.models import Wallet
    wallets = Wallet.objects.filter(stripe_account_id=connect_account_id)
    if wallets.exists():
        return wallets.first().user
    return None


class StripeCustomer(models.Model):
    STATUS_CHOICE = (
        ('active', 'Active'),
        ('past_due', 'Past Due'),
        ('unpaid', 'Unpaid'),
        ('canceled', 'Canceled'),
        ('incomplete', 'Incomplete'),
        ('incomplete_expired', 'Incomplete Expired'),
        ('trialing', 'Trialing'),
        ('paused', 'Paused'),
    )

    user = models.OneToOneField(
        get_user_model(),
        on_delete=models.CASCADE,
        related_name="stripe_customer"
    )
    customer_id = models.CharField(max_length=255, null=True, blank=True, help_text="Stripe Customer ID")
    default_payment_method_id = models.CharField(max_length=255, null=True, blank=True,
                                                 help_text="Saved default card PaymentMethod ID")
    customer_full_response = models.JSONField(null=True, blank=True)
    payment_method_full_response = models.JSONField(null=True, blank=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICE, default='active')
    metadata = models.JSONField(null=True, blank=True)

    created = models.DateTimeField(null=True, blank=True)
    modified = models.DateTimeField(auto_now=True, null=True, blank=True)

    class Meta:
        ordering = ['created']
        verbose_name = 'Stripe Customer'
        verbose_name_plural = 'Stripe Customers'

    def __str__(self):
        return f'{self.user}'

    def active_subscriptions(self):
        return self.subscriptions.filter(status="active")

    def get_default_payment_method(self):
        try:
            return self.payment_methods.get(is_default=True)
        except PaymentMethod.DoesNotExist:
            return None

    def get_payment_methods(self):
        return self.payment_methods.all()

    def sync_payment_methods_from_stripe(self):
        """Sync payment methods from Stripe to our database"""
        try:
            payment_methods = stripe.PaymentMethod.list(
                customer=self.customer_id,
                type="card"
            )

            for pm in payment_methods.data:
                self.update_or_create_payment_method(pm)

            return True
        except Exception as e:
            # Handle error appropriately
            return False

    def update_or_create_payment_method(self, stripe_pm):
        """Create or update a payment method from Stripe data"""
        card = stripe_pm.card

        defaults = {
            'card_type': card.brand,
            'last4': card.last4,
            'exp_month': card.exp_month,
            'exp_year': card.exp_year,
            'fingerprint': card.fingerprint,
            'billing_name': stripe_pm.billing_details.name,
            'billing_email': stripe_pm.billing_details.email,
            'billing_phone': stripe_pm.billing_details.phone,
            'address_line1': stripe_pm.billing_details.address.line1,
            'address_line2': stripe_pm.billing_details.address.line2,
            'address_city': stripe_pm.billing_details.address.city,
            'address_state': stripe_pm.billing_details.address.state,
            'address_country': stripe_pm.billing_details.address.country,
            'address_zip': stripe_pm.billing_details.address.postal_code,
            'full_response': stripe_pm,
        }

        payment_method, created = PaymentMethod.objects.update_or_create(
            payment_method_id=stripe_pm.id,
            stripe_customer=self,
            defaults=defaults
        )

        # Check if this is the default payment method in Stripe
        customer = stripe.Customer.retrieve(self.customer_id)
        if customer.invoice_settings.default_payment_method == stripe_pm.id:
            payment_method.is_default = True
            payment_method.save()

        return payment_method


class PaymentMethod(models.Model):
    CARD_TYPES = (
        ('visa', 'Visa'),
        ('mastercard', 'MasterCard'),
        ('amex', 'American Express'),
        ('discover', 'Discover'),
        ('jcb', 'JCB'),
        ('diners', 'Diners Club'),
        ('unknown', 'Unknown'),
    )

    stripe_customer = models.ForeignKey(
        StripeCustomer,
        on_delete=models.CASCADE,
        related_name="payment_methods"
    )
    payment_method_id = models.CharField(max_length=255, unique=True, help_text="Stripe PaymentMethod ID")
    is_default = models.BooleanField(default=False, help_text="Is this the default payment method?")

    # Card details
    card_type = models.CharField(max_length=20, choices=CARD_TYPES, default='unknown')
    last4 = models.CharField(max_length=4)
    exp_month = models.PositiveSmallIntegerField()
    exp_year = models.PositiveSmallIntegerField()
    fingerprint = models.CharField(max_length=255, blank=True, null=True)

    # Billing details
    billing_name = models.CharField(max_length=255, blank=True, null=True)
    billing_email = models.CharField(max_length=255, blank=True, null=True)
    billing_phone = models.CharField(max_length=50, blank=True, null=True)

    # Address
    address_line1 = models.CharField(max_length=255, blank=True, null=True)
    address_line2 = models.CharField(max_length=255, blank=True, null=True)
    address_city = models.CharField(max_length=255, blank=True, null=True)
    address_state = models.CharField(max_length=255, blank=True, null=True)
    address_country = models.CharField(max_length=2, blank=True, null=True)  # ISO country code
    address_zip = models.CharField(max_length=25, blank=True, null=True)

    # Metadata
    full_response = models.JSONField(null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    modified = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_default', '-created']
        verbose_name = 'Payment Method'
        verbose_name_plural = 'Payment Methods'

    def __str__(self):
        return f"{self.get_card_type_display()} ****{self.last4}"

    def save(self, *args, **kwargs):
        # Ensure only one default payment method per customer
        if self.is_default:
            PaymentMethod.objects.filter(
                stripe_customer=self.stripe_customer,
                is_default=True
            ).update(is_default=False)
        super().save(*args, **kwargs)

    @property
    def exp_date(self):
        return f"{self.exp_month:02d}/{self.exp_year}"

    @property
    def is_expired(self):
        from datetime import date
        today = date.today()
        return today.year > self.exp_year or (today.year == self.exp_year and today.month > self.exp_month)


class Subscription(models.Model):
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('past_due', 'Past Due'),
        ('unpaid', 'Unpaid'),
        ('canceled', 'Canceled'),
        ('incomplete', 'Incomplete'),
        ('incomplete_expired', 'Incomplete Expired'),
        ('trialing', 'Trialing'),
        ('paused', 'Paused'),
    )

    customer = models.ForeignKey(
        StripeCustomer,
        on_delete=models.CASCADE,
        related_name="subscriptions"
    )
    subscription_id = models.CharField(max_length=255, help_text="Stripe Subscription ID")
    price = models.ForeignKey('Price', on_delete=models.SET_NULL, null=True, blank=True)

    start_date = models.DateTimeField(null=True, blank=True)
    end_date = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, null=True, blank=True)

    full_response = models.JSONField(null=True, blank=True)

    created = models.DateTimeField(null=True, blank=True)
    modified = models.DateTimeField(auto_now=True, null=True, blank=True)
    allowed_actions = ['']

    class Meta:
        ordering = ['created']
        verbose_name = 'Stripe Subscription'
        verbose_name_plural = 'Stripe Subscriptions'

    def __str__(self):
        return f"{self.customer.user} - {self.price.product.name} ({self.status})"

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return ['customer', 'subscription_id', 'price', 'start_date', 'end_date', 'status', 'modified']

    def get_action_urls(self, user):
        return get_action_urls(self, user, False)

    @property
    def can_be_paused(self):
        """Check if subscription can be paused"""
        return self.status in ['active', 'trialing']

    @property
    def can_be_resumed(self):
        """Check if subscription can be resumed"""
        return self.status == 'paused'

    @property
    def can_be_reactivated(self):
        """
        Check if this subscription can be reactivated.
        Only subscriptions canceled with cancel_at_period_end can be reactivated.
        """
        if self.status != 'canceled':
            return False

        # Check if the end date is in the future (still within the billing period)
        if self.end_date and self.end_date > timezone.now():
            return True

        return False

    @property
    def is_permanently_canceled(self):
        """Check if subscription is permanently canceled (beyond grace period)"""
        if self.status != 'canceled':
            return False

        # If end date is in the past, it's permanently canceled
        if self.end_date and self.end_date <= timezone.now():
            return True

        return False

    def check_stripe_status(self):
        """Check the current status in Stripe and update local record"""
        try:
            stripe_sub = stripe.Subscription.retrieve(self.subscription_id)
            self.status = stripe_sub.status
            self.full_response = stripe_sub

            if hasattr(stripe_sub, 'current_period_end'):
                self.end_date = datetime.fromtimestamp(stripe_sub.current_period_end)
            self.save()
            return True
        except stripe.error.StripeError:
            return False

    def has_access(self):
        """
        method to check if user has access to the service
        """
        now = timezone.now()

        # Active and trialing subscriptions have access
        if self.status in ['active', 'trialing']:
            return True, self.end_date

        # PAUSED subscriptions should NOT have access
        # Canceled subscriptions have access until end date
        elif self.status == 'canceled' and self.end_date and self.end_date > now:
            return True, self.end_date

        # Past due and unpaid might have limited access
        elif self.status in ['past_due', 'unpaid']:
            grace_period = now + timedelta(days=7)  # Short grace period
            return True, grace_period

        # No access for other statuses (including paused)
        else:
            return False, None


class Product(models.Model):
    id = models.CharField(max_length=255, primary_key=True)
    image = models.URLField(help_text="Image URL", null=True, blank=True)
    name = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    default_price = models.CharField(
        max_length=255, help_text="The ID of the Price object that is the default price for this product.",
        null=True, blank=True
    )
    features = models.JSONField(null=True, blank=True)

    metadata = models.JSONField(null=True, blank=True)
    full_response = models.JSONField(null=True, blank=True)

    # PERMISSIONS
    active = models.BooleanField(default=True)
    created = models.DateTimeField()

    class Meta:
        ordering = ['created']
        verbose_name = 'Stripe Package'
        verbose_name_plural = 'Stripe Packages'

    def __str__(self):
        return self.name

    def get_features_list(self):
        features = self.features
        features_list = []
        if features:
            for feat in features:
                features_list.append(feat['name'])
            return features
        return None


class Price(models.Model):
    TYPE_CHOICES = (
        ('recurring', 'Recurring'),
        ('one_time', 'One Time'),
    )
    USAGE_TYPE = (
        ('metered', 'Metered'),
        ('licensed', 'Licensed'),
    )
    INTERVAL_CHOICES = (
        ('month', 'Month'),
        ('year', 'Year'),
    )
    SUBSCRIPTION_CHOICES = (
        ('telemedicine', 'Telemedicine'),
        ('telepharmacy', 'TelePharmacy'),
        ('billing', 'Billing Software'),
    )
    id = models.CharField(max_length=255, primary_key=True)
    subscription_category = models.CharField(choices=SUBSCRIPTION_CHOICES, default='telemedicine', max_length=30)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="product")
    currency = models.CharField(
        max_length=255, help_text="Three-letter ISO currency code"
    )
    unit_amount = models.IntegerField(
        help_text="The unit amount in cents to be charged, represented as a "
                  "whole integer if possible. Only set if billing_scheme=per_unit."
    )

    recurring = models.JSONField(null=True, blank=True)
    recurring_interval = models.CharField(
        max_length=100, default='month',
        choices=INTERVAL_CHOICES,
        help_text="he frequency at which a subscription is billed. One of day, week, month or year."
    )
    recurring_interval_count = models.IntegerField(default=1)
    recurring_usage_type = models.CharField(
        max_length=100, default='licensed', choices=USAGE_TYPE,
        help_text="One of metered or licensed."
    )

    metadata = models.JSONField(null=True, blank=True)
    full_response = models.JSONField(null=True, blank=True)

    type = models.CharField(max_length=50, default='recurring', choices=TYPE_CHOICES)
    active = models.BooleanField(default=True)
    created = models.DateTimeField()

    class Meta:
        ordering = ['created']
        verbose_name = 'Stripe Package Price'
        verbose_name_plural = 'Stripe Packages Prices'

    def __str__(self):
        return f"{self.product.name} - {self.unit_amount} {self.currency}"

    def get_real_price(self):
        return int(self.unit_amount / 100)


class Refund(models.Model):
    REFUND_CHOICE = (
        ('duplicate', 'Duplicate'),
        ('fraudulent', 'Fraudulent'),
        ('requested_by_customer', 'Requested by Customer'),
    )

    STATUS_CHOICE = (
        ('pending', 'Pending'),
        ('succeeded', 'Succeeded'),
        ('failed', 'Failed'),
    )

    refund_id = models.CharField(max_length=255, help_text="The ID of the RefundId in Stripe.")
    payment_intent_id = models.CharField(max_length=255, help_text="The ID of the PaymentIntent in Stripe.")
    amount = models.IntegerField(help_text="Refund amount.")
    reason = models.CharField(
        max_length=30,
        choices=REFUND_CHOICE,
        default='requested_by_customer',
        help_text="Reason for the refund.",
    )
    description = models.TextField(blank=True, help_text="Additional information about the refund.")

    # Generic relation fields
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        help_text="The type of the related object.",
    )
    object_id = models.PositiveIntegerField(null=True, blank=True, help_text="The ID of the related object.")
    related_object = GenericForeignKey('content_type', 'object_id')

    refund_full_response = models.JSONField(null=True, blank=True)

    status = models.CharField(
        max_length=30,
        default='',
        help_text="The status of the refund.",
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Refund {self.id} for PaymentIntent {self.payment_intent_id}"

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Stripe Refund'
        verbose_name_plural = 'Stripe Refunds'


class Transfer(models.Model):
    """
    available to input: amount*,  currency*, description, destination*, meta_data, source_type, transfer_group
    visit: https://stripe.com/docs/api/transfers/create
    alert: only required parameters are available locally.
    review: https://stripe.com/docs/connect/separate-charges-and-transfers#transfer-options
    """

    user = models.ForeignKey(get_user_model(), on_delete=models.CASCADE)

    id = models.CharField(
        editable=False,
        max_length=255, primary_key=True, unique=True, help_text="Stripe Transfer ID"
    )
    amount = models.FloatField(
        help_text="A positive integer in cents representing how much to transfer."
    )
    currency = models.CharField(max_length=255, help_text="Three-letter ISO currency code")
    description = models.CharField(
        max_length=255, null=True,
        help_text="An arbitrary string attached to the object. Often useful for displaying to users."
    )
    destination = models.CharField(max_length=255)
    metadata = models.JSONField(
        null=True, blank=True,
        help_text="Set of key-value pairs that you can attach to an object. "
                  "This can be useful for storing additional information"
    )

    destination_payment = models.CharField(
        max_length=255,
        help_text="If the destination is a Stripe account, this will be the ID of the payment "
                  "that the destination account received for the transfer."
    )
    source_type = models.CharField(
        max_length=255, help_text="The source balance this transfer came from. One of card, fpx, or bank_account."
    )

    created = models.DateTimeField()
    full_response = models.JSONField(null=True, blank=True)

    class Meta:
        get_latest_by = "created"
        ordering = ["-created"]
        verbose_name_plural = "Transfers"

    def __str__(self):
        return f"Transfer {self.id}"

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return ['amount', 'currency', 'description', 'created', ]

    def get_action_urls(self, user):
        return get_action_urls(self, user, False)


class Payout(models.Model):
    """
        available to input: amount*,  currency*, description, meta_data, statement_descriptor, source_type, transfer_group,
                            destination, me1thod, source_type
        visit: https://stripe.com/docs/api/payouts/create
        alert: only required parameters are available locally.
    """

    PAYOUT_STATUS_CHOICES = (
        ("pending", "Pending"),
        ("paid", "Paid"),
        ("failed", "Failed"),
        ("canceled", "Canceled"),
        ("in_transit", "In Transit"),
    )
    PAYOUT_TYPE_CHOICES = (
        ("bank_account", "Bank Account"),
        ("card", "Card"),
    )

    id = models.CharField(max_length=255, primary_key=True, unique=True, help_text="Stripe Payout ID")
    user = models.ForeignKey(get_user_model(), on_delete=models.SET_NULL, null=True, blank=True)
    amount = models.FloatField(help_text="A positive integer in cents representing how much to transfer.")

    currency = models.CharField(max_length=50, help_text="Three-letter ISO currency code")
    description = models.CharField(
        null=True, blank=True,
        max_length=1000, help_text="An arbitrary string attached to the object. Often useful for displaying to users."
    )

    destination = models.CharField(max_length=255, help_text="ID of the bank account or card the payout was sent to.")
    failure_balance_transaction = models.CharField(
        max_length=255, null=True, blank=True, help_text="ID of the balance transaction that failed."
    )
    failure_code = models.CharField(
        max_length=255, null=True, help_text="https://stripe.com/docs/api/payouts/failures"
    )
    failure_message = models.CharField(
        max_length=255, null=True,
        help_text="Message to user further explaining reason for payout failure if available."
    )
    metadata = models.JSONField()
    original_payout = models.CharField(max_length=255, null=True)
    source_type = models.CharField(
        max_length=255, help_text="The source balance this payout came from. One of card, fpx, or bank_account."
    )
    statement_descriptor = models.CharField(
        max_length=255, null=True, blank=True,
        help_text="Extra information about a payout to be displayed on the user’s bank statement."
    )

    arrival_date = models.DateTimeField(help_text="Date the payout is expected to arrive in the bank.")
    created = models.DateTimeField(help_text="Date the payout was created.")

    # Current status of the payout: paid, pending, in_transit, canceled or failed.
    # A payout is pending until it is submitted to the bank, when it becomes in_transit.
    # The status then changes to paid if the transaction goes through,
    # or to failed or canceled (within 5 business days).
    # Some failed payouts may initially show as paid but then change to failed.
    status = models.CharField(max_length=50, default="pending", choices=PAYOUT_STATUS_CHOICES)
    type = models.CharField(
        max_length=50, default="bank_account", choices=PAYOUT_TYPE_CHOICES,
        help_text="The type of the payout: 'bank_account' or 'card'"
    )

    full_response = models.JSONField(null=True, blank=True)

    class Meta:
        ordering = ["-created"]

    def __str__(self):
        return f"Payout {self.id}"

    def save(self, force_insert=False, force_update=False, using=None, update_fields=None):
        connect_id = get_connect_account_id(self.destination)
        if connect_id:
            user = get_user(connect_id)
            if user:
                self.user = user

        return super().save(force_insert, force_update, using, update_fields)

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return ['amount', 'currency', 'failure_code', 'type', 'status']

    def get_action_urls(self, user):
        return get_action_urls(self, user, False)


class ExternalAccount(models.Model):
    OBJECT_TYPE = (
        ("card", "Card"),
        ("bank_account", "Bank Account"),
    )

    id = models.CharField(max_length=255, primary_key=True, unique=True, help_text="Stripe Payout ID")
    account_id = models.CharField(max_length=255, unique=False)

    user = models.ForeignKey(get_user_model(), on_delete=models.SET_NULL, null=True, blank=False, editable=False)
    object = models.CharField(max_length=50, choices=OBJECT_TYPE, default="bank_account")
    country = models.CharField(max_length=255, null=True, blank=True)
    fingerprint = models.CharField(max_length=255, null=True, blank=True)
    full_response = models.JSONField(null=True, blank=True)
    last4 = models.CharField(max_length=255, null=True, blank=True)
    metadata = models.JSONField(null=True, blank=True)

    bank_status = models.CharField(max_length=255, null=True, blank=True)
    bank_account_holder_name = models.CharField(max_length=255, null=True, blank=True)
    bank_account_holder_type = models.CharField(max_length=255, null=True, blank=True)
    bank_bank_name = models.CharField(max_length=255, null=True, blank=True)
    bank_routing_number = models.CharField(max_length=255, null=True, blank=True)
    bank_currency = models.CharField(max_length=255, null=True, blank=True)

    card_address_city = models.CharField(max_length=255, null=True, blank=True)
    card_address_country = models.CharField(max_length=255, null=True, blank=True)
    card_address_line1 = models.CharField(max_length=255, null=True, blank=True)
    card_address_line1_check = models.CharField(max_length=255, null=True, blank=True)
    card_address_line2 = models.CharField(max_length=255, null=True, blank=True)
    card_address_state = models.CharField(max_length=255, null=True, blank=True)
    card_address_zip = models.CharField(max_length=255, null=True, blank=True)
    card_address_zip_check = models.CharField(max_length=255, null=True, blank=True)
    card_brand = models.CharField(max_length=255, null=True, blank=True)
    card_cvc_check = models.CharField(max_length=255, null=True, blank=True)
    card_last4 = models.CharField(max_length=255, null=True, blank=True)
    card_exp_month = models.SmallIntegerField(null=True, blank=True)
    card_exp_year = models.SmallIntegerField(null=True, blank=True)
    card_funding = models.CharField(max_length=255, null=True, blank=True)
    card_name = models.CharField(max_length=255, null=True, blank=True)
    card_tokenization_method = models.CharField(max_length=255, null=True, blank=True)
    card_wallet = models.CharField(max_length=255, null=True, blank=True)

    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f'Bank Account: {self.id}'

    def is_card(self):
        return self.object == 'card'

    def save(self, force_insert=False, force_update=False, using=None, update_fields=None):
        user = get_user(self.account_id)
        if user:
            self.user = user
        return super().save(force_insert, force_update, using, update_fields)
