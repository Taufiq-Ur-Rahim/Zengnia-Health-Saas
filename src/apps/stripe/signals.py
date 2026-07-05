from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.db.models.signals import post_save
from django.dispatch import receiver

from src.apps.stripe.models import Subscription
from src.core.model_lookup import MODEL_CLASS_LOOKUP

SUBSCRIPTION_MODEL_PERMISSIONS = {
    'telemedicine': {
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
                         | MODEL_CLASS_LOOKUP['doctor'].keys()
        }
    },
    'telepharmacy': {
        model: ['view', 'add', 'change', 'delete']
        for model in MODEL_CLASS_LOOKUP['telepharmacy'].keys()
    },
    'billing': {
        model: ['view', 'add', 'change', 'delete']
        for model in MODEL_CLASS_LOOKUP['billing'].keys()
        |MODEL_CLASS_LOOKUP['users'].keys()
    }
}


@receiver(post_save, sender=Subscription)
def assign_subscription_permissions(sender, instance, created, **kwargs):
    """
    Assign permissions when user buys a subscription.
    """
    if created:
        # Only assign if active or trialing
        if instance.status not in ["active", "trialing"]:
            return

        subscription_category = instance.price.subscription_category
        if subscription_category not in SUBSCRIPTION_MODEL_PERMISSIONS:
            return

        role_perms = SUBSCRIPTION_MODEL_PERMISSIONS[subscription_category]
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
                permissions = Permission.objects.filter(codename__in=codenames)
                permissions_to_add.extend(permissions)
            except ContentType.DoesNotExist:
                continue

        if permissions_to_add:
            instance.customer.user.user_permissions.add(*permissions_to_add)
            print(f"[DEBUG] Assigned {len(permissions_to_add)} permissions to user '{instance.customer.user.username}'")
        else:
            print(f"[DEBUG] No permissions assigned for subscription {subscription_category}")
