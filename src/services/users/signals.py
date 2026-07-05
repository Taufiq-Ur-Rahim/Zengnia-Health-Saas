from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.db.models.signals import post_save
from django.dispatch import receiver
from src.core.model_lookup import MODEL_CLASS_LOOKUP
from src.services.organization.models import Organization
from src.services.telepharmacy.models import Pharmacy
from src.services.users.models import User

ROLE_MODEL_PERMISSIONS = {
    'owner': {
        model: ['view', 'add', 'change', 'delete']
        for model in MODEL_CLASS_LOOKUP['organization'].keys()
                     | MODEL_CLASS_LOOKUP['finance'].keys()
                     | MODEL_CLASS_LOOKUP['stripe'].keys()
    },
    'doctor': {
        'prescriptionrequest': ['view', 'add', 'change', 'delete'],
        'prescriptionrequestItem': ['view', 'add', 'change', 'delete'],
        'prescriptionorder': ['view', 'change'],
        'prescriptionorderItem': ['view'],
        'prescriptionrefillrequest': ['view'],
        'refillrequestitem': ['view', 'add', 'change', 'delete'],
        'refillorderlink': ['view'],
        'prescriptionshipment': ['view'],
        **{
            model: ['view', 'add', 'change', 'delete']
            for model in MODEL_CLASS_LOOKUP['appointment'].keys()
                         | MODEL_CLASS_LOOKUP['consultation'].keys()
                         | MODEL_CLASS_LOOKUP['ehr'].keys()
        }
    },
    'pharmacist': {
        'drugcategory': ['view', 'add', 'change', 'delete'],
        'druginventory': ['view', 'add', 'change', 'delete'],
        'prescriptionrequest': ['view', 'add', 'change', 'delete'],
        'prescriptionrequestItem': ['view', 'add', 'change', 'delete'],
        'prescriptionorder': ['view', 'add', 'change', 'delete'],
        'prescriptionorderItem': ['view', 'add', 'change', 'delete'],
        'prescriptionrefillrequest': ['view', 'add', 'change', 'delete'],
        'refillrequestitem': ['view', 'add', 'change', 'delete'],
        'refillorderlink': ['view', 'add', 'change', 'delete'],
        'billingtransaction': ['view', 'add', 'change', 'delete'],
        'prescriptionshipment': ['view', 'add', 'change', 'delete'],
        'pharmacistconsultation': ['view', 'add', 'change', 'delete'],
        'pharmacistconsultationnote': ['view', 'add', 'change', 'delete'],
    },
    'biller': {
        model: ['view', 'add', 'change', 'delete']
        for model in MODEL_CLASS_LOOKUP['billing'].keys()
    },
    'patient': {
        'appointment': ['view', 'add', 'change', 'delete'],
        'doctor': ['view'],
        'pharmacistconsultation': ['view', 'add'],
        'pharmacistconsultationnote': ['view', 'add'],
        'appointmentconsultation': ['view', 'add'],
        'appointmentconsultationnote': ['view', 'add'],
        'prescriptionrequest': ['view', 'add', 'change', 'delete'],
        'prescriptionrequestItem': ['view', 'add', 'change', 'delete'],
        'prescriptionorder': ['view', 'change'],
        'prescriptionorderItem': ['view'],
        'prescriptionrefillrequest': ['view'],
        'refillrequestitem': ['view', 'add', 'change', 'delete'],
        'refillorderlink': ['view'],
        'medicalrecord': ['view', 'add', 'change', 'delete'],
        'medicalrecorddocument': ['view', 'add', 'change', 'delete'],
        'patientinsurance': ['view', 'add', 'change', 'delete'],
        'claimrequest': ['view', 'add', 'change', 'delete'],
        'insuranceclaim': ['view'],
        'invoice': ['view'],
        **{
            model: ['view']
            for model in (
                MODEL_CLASS_LOOKUP['ehr'].keys()
            )
        }
    }
}


@receiver(post_save, sender=User)
def assign_role_permissions(sender, instance, created, **kwargs):
    if not created:
        return

    role = instance.role
    if role not in ROLE_MODEL_PERMISSIONS:
        return

    role_perms = ROLE_MODEL_PERMISSIONS[role]
    permissions_to_add = []

    for model_name, perms in role_perms.items():
        model_class = None
        for models_dict in MODEL_CLASS_LOOKUP.values():
            if model_name in models_dict:
                model_class = models_dict[model_name]
                break

        if not model_class:
            continue

        try:
            content_type = ContentType.objects.get_for_model(model_class)

            codenames = [f"{perm_code}_{model_class._meta.model_name}" for perm_code in perms]
            permissions = Permission.objects.filter(
                codename__in=codenames
            )
            permissions_to_add.extend(permissions)

            for codename in codenames:
                if not permissions.filter(codename=codename).exists():
                    print(f"[WARNING] Permission '{codename}' does not exist for model '{model_name}'")
        except ContentType.DoesNotExist:
            print(f"[ERROR] ContentType for model '{model_name}' does not exist.")
            continue

    if permissions_to_add:
        instance.user_permissions.add(*permissions_to_add)
        print(f"[DEBUG] Assigned {len(permissions_to_add)} permissions to user '{instance.username}'")
    else:
        print(f"[DEBUG] No permissions assigned to user '{instance.username}'")


@receiver(post_save, sender=User)
def create_related_models(sender, instance, created, **kwargs):
    if created:
        if instance.role == "owner":
            Organization.objects.create(owned_by=instance)
            Pharmacy.objects.create(user=instance)
