from cities_light.models import City, Region, Country
from django.apps import apps
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.db import models
from django.contrib.auth.models import AbstractUser, Permission, GroupManager
from django.db.models.signals import post_save
from django.dispatch import receiver
from django_resized import ResizedImageField
from phonenumber_field.modelfields import PhoneNumberField
from smart_selects.db_fields import ChainedForeignKey

from src.core.bll import get_action_urls


class User(AbstractUser):
    allowed_actions = ["detail"]
    MEMBER_TYPE = (
        ('owner', 'Owner'),
        ('doctor', 'Doctor'),
        ('pharmacist', 'Pharmacist'),
        ('biller', 'Biller'),
        ('patient', 'Patient'),
    )
    email = models.EmailField(unique=True, max_length=200)
    profile_image = ResizedImageField(
        upload_to='users/images/profiles/', null=True, blank=True, size=[250, 250], quality=75, force_format='PNG',
        help_text='size of logo must be 250*250 and format must be png image file', crop=['middle', 'center']
    )
    phone_number = PhoneNumberField(null=True, blank=True)
    gender = models.CharField(
        max_length=200, choices=[
            ('male', 'Male'),
            ('female', 'Female'),
            ('other', 'Other')
        ], help_text="Select Gender", default='male')

    date_of_birth = models.DateField(null=True, blank=True)

    is_organizational = models.BooleanField(default=True,
                                            help_text="This user is related to some organization/Hospital")
    role = models.CharField(
        max_length=200, choices=MEMBER_TYPE, default="patient", help_text="Select User Role", null=True, blank=True)

    REQUIRED_FIELDS = ["username"]
    USERNAME_FIELD = "email"

    class Meta:
        ordering = ['-id']
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def __str__(self):
        return self.username

    def delete(self, *args, **kwargs):
        self.profile_image.delete(save=True)
        super(User, self).delete(*args, **kwargs)

    def get_organization(self):
        """
        Return the organization for this user:
        - If user is an owner: return the organization they own
        - If user is doctor/pharmacist/biller/patient: return organization via OrganizationMember
        - Else: None
        """
        if hasattr(self, "organization"):
            return self.organization

        org_member = self.organization_memberships.filter(is_active=True).select_related("organization").first()
        if org_member:
            return org_member.organization
        return None

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return [
            'profile_image', 'username', 'email', 'gender', 'date_of_birth', 'date_joined'
        ]

    def get_action_urls(self, user):
        return get_action_urls(self, user, False)

    def delete(self, *args, **kwargs):
        self.profile_image.delete(save=True)
        super(User, self).delete(*args, **kwargs)

    def get_doctor(self):
        """
        Returns the related Doctor object if the user is a doctor,
        otherwise returns None.
        """
        if self.role != 'doctor':
            return None
        return getattr(self, 'doctor_profile', None)

    def get_full_name_or_username(self):
        if self.get_full_name():
            return self.get_full_name()
        return self.username

    def get_user_wallet(self):
        wallet = apps.get_model('finance', 'Wallet')
        wallet, created = wallet.objects.get_or_create(user=self)
        return wallet

    def is_stripe_connected(self):
        return self.get_user_wallet().is_stripe_connected()

    def is_stripe_account_active(self):
        return self.get_user_wallet().is_stripe_account_active()

    def get_available_balance(self):
        return self.get_user_wallet().get_available_balance()

    def get_pending_balance(self):
        return self.get_user_wallet().get_pending_balance()

    def get_connect_balance(self):
        return self.get_user_wallet().get_connect_balance()

    def get_subscription(self):
        return self.get_user_wallet().get_subscription()

    def get_charges(self):
        Charge = apps.get_model('admins', 'Charge')
        return Charge.objects.filter(user=self)

    def get_total_charges(self):
        total_charges = self.get_charges().aggregate(
            total_charges=models.Sum('fee_amount')
        )['total_charges'] or 0
        return total_charges

    def get_pending_charges(self):
        total_unpaid_fee = self.get_charges().filter(
            is_paid=False).aggregate(
            total_unpaid_fee=models.Sum('fee_amount'))[
                               'total_unpaid_fee'] or 0
        return total_unpaid_fee

    def get_paid_charges(self):
        total_paid_fee = self.get_charges().filter(
            is_paid=True).aggregate(
            total_unpaid_fee=models.Sum('fee_amount'))[
                             'total_paid_fee'] or 0
        return total_paid_fee

    def is_vendor_and_provides_shipment(self):
        vendor = self.get_vendor()
        if vendor:
            return vendor.provide_shipment
        return False

    def get_org_owner(self):
        """
        Return the organization owner User for this user.
        - If the user is owner: return self
        - Else: find organization via OrganizationMember and return its owner
        """
        # Case 1: User is owner of org
        if hasattr(self, "organization"):
            return self

        # Case 2: User is an organization member
        org_member = self.organization_memberships.select_related("organization").first()
        if not org_member:
            return self  # fallback: no org membership

        organization = org_member.organization

        # Find the owner of this organization
        owner_user = getattr(organization, "owned_by", None)
        if owner_user:
            return owner_user

        return self

    def get_pharmacy(self):
        """
        Return the Pharmacy linked with this user.
        - If the user has a pharmacy profile (via OneToOneField): return it.
        - If user is an organization member with pharmacist role, fetch pharmacy via org.
        - Else: None
        """
        # Case 1: Directly linked pharmacy
        if hasattr(self, "pharmacy"):
            return self.pharmacy

        # Case 2: User is a pharmacist in an organization
        org_member = self.organization_memberships.filter(
            role="pharmacist", is_active=True
        ).select_related("organization").first()

        if org_member:
            from src.services.telepharmacy.models import Pharmacy
            pharmacy = Pharmacy.objects.filter(user=org_member.user).first()
            return pharmacy

        return None


class UserAddress(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="address")
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True, null=True)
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

    zip_code = models.CharField(max_length=20)

    def __str__(self):
        return f"{self.address_line1}, {self.city}, {self.country}"


@receiver(post_save, sender=settings.AUTH_USER_MODEL, dispatch_uid="user_registered")
def on_user_registration(sender, instance, created, **kwargs):
    """
    :TOPIC if user creates at any point the statistics model will be initialized
    :param sender:
    :param instance:
    :param created:
    :param kwargs:
    :return:
    """
    pass
