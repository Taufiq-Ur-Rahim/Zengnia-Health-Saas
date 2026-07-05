from cities_light.models import Country, Region, City
from django.db import models
from django_resized import ResizedImageField
from smart_selects.db_fields import ChainedForeignKey
from tinymce.models import HTMLField
from django.contrib.auth import get_user_model
from phonenumber_field.modelfields import PhoneNumberField
from django.utils.translation import gettext_lazy as _
from src.core.bll import get_action_urls
from src.services.users.models import User


class Department(models.Model):
    allowed_actions = ["update", "delete"]
    name = models.CharField(max_length=255, unique=True, help_text=_("Name of the department"))
    department_code = models.CharField(max_length=255, unique=True, help_text=_("Unique code for the department"))
    department_head = models.ForeignKey(
        get_user_model(), on_delete=models.SET_NULL, null=True, blank=True,
        related_name='department_head', help_text=_("Head of the department")
    )
    department_email = models.EmailField(
        max_length=255, null=True, blank=True,
        help_text=_("Email address for the department (optional)")
    )
    department_phone = PhoneNumberField(
        null=True, blank=True, help_text=_("Phone number for the department (optional)")
    )
    is_active = models.BooleanField(default=True, help_text=_("Is the department active?"))
    description = models.TextField(blank=True, null=True, help_text=_("Optional description"))

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = _("Department")
        verbose_name_plural = _("Departments")
        ordering = ['name']

    @property
    def get_display_fields(self):
        """Return fields that should be displayed in the template."""
        return [
            'name', 'department_code', 'department_head', 'department_email', 'department_phone',
            'description', 'is_active', 'created_at'
        ]

    def get_action_urls(self, user):
        return get_action_urls(self, user, True)


# DONE : VERIFIED
class Organization(models.Model):
    thumbnail_image = ResizedImageField(
        upload_to='organization/images/logo', null=True, blank=True, size=[250, 250], quality=75, force_format='PNG',
        help_text='size of logo must be 250*250 and format must be png image file', crop=['middle', 'center']
    )
    name = models.CharField(max_length=255, verbose_name="Name", null=True, blank=False)
    tagline = models.CharField(max_length=255, verbose_name="Organization Tagline", null=True, blank=True)
    accreditation = models.CharField(max_length=255, blank=True, null=True)
    established_year = models.DateField(null=True, blank=True)

    phone = PhoneNumberField(region='US', null=True, blank=False)
    email = models.EmailField(max_length=255, null=True, blank=False)
    address = models.CharField(max_length=255, null=True, blank=False)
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

    license_number = models.CharField(max_length=200, null=True, blank=True)
    license_expiry_date = models.DateField(null=True, blank=True)
    license_document = models.FileField(upload_to='org_licenses/', blank=True, null=True)
    verification_status = models.CharField(max_length=20, choices=[
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ], default='pending')
    verification_notes = models.TextField(blank=True, null=True)
    other_documents = models.FileField(upload_to='org_documents/', blank=True, null=True)

    description = models.TextField(verbose_name="Organization short description", null=True, blank=True)
    content = HTMLField(verbose_name="Organization detailed down description", null=True, blank=True)
    note = models.TextField(
        help_text="Write an important note for this organization, only for administration use",
        null=True, blank=True
    )

    owned_by = models.OneToOneField(get_user_model(), on_delete=models.CASCADE, related_name='organization')

    is_active = models.BooleanField(default=True)
    is_completed = models.BooleanField(default=False)
    created_on = models.DateTimeField(auto_now_add=True)
    updated_on = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_on']

    def __str__(self):
        return self.name or "Unnamed Organization"

    def get_department_count(self):
        """Return the number of unique departments in this organization"""
        return self.doctors.values('doctor_department').distinct().count()

    def get_active_doctors_count(self):
        """Return the number of active doctors in this organization"""
        return self.doctors.filter(is_active=True).count()

    def delete(self, using=None, keep_parents=False):
        User = get_user_model()
        User.objects.filter(organization=self).delete()
        return super().delete(using=using, keep_parents=keep_parents)


class OrganizationMember(models.Model):
    MEMBER_TYPE = (
        ('owner', 'Owner'),
        ('doctor', 'Doctor'),
        ('pharmacist', 'Pharmacist'),
        ('biller', 'Biller'),
        ('patient', 'Patient'),
    )
    organization = models.ForeignKey(
        "Organization",
        on_delete=models.CASCADE,
        related_name="members",
        help_text=_("Organization this member belongs to"),
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="organization_memberships",
        help_text=_("User who is a member of this organization"),
    )
    role = models.CharField(
        max_length=50,
        choices=MEMBER_TYPE,
        default='doctor',
        help_text=_("Role of the user within the organization"),
    )
    is_active = models.BooleanField(default=True)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("organization", "user")
        verbose_name = _("Organization Member")
        verbose_name_plural = _("Organization Members")

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.organization.name} ({self.role})"
