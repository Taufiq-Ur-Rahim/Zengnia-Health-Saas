from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import DigitalSignatureProfile
from ..doctor.models import Doctor


@receiver(post_save, sender=Doctor)
def create_signature_profile(sender, instance, created, **kwargs):
    """Auto-create signature profile for new doctors"""
    # # if created and instance.can_prescribe:
    # if created : #changed by zian, doctor has no can_prescribe
    #     # DigitalSignatureProfile.objects.create(prescriber=instance)
    #     profile = DigitalSignatureProfile(prescriber=instance)
    #     profile.generate_key_pair() # valid_from field cannot be null, so generate populate the valid_from field
    #     profile.save()
    pass


@receiver(post_save, sender=DigitalSignatureProfile)
def check_certificate_expiry(sender, instance, **kwargs):
    """Check and deactivate expired certificates"""
    # if instance.is_active and instance.valid_until < timezone.now():
    #     instance.is_active = False
    #     instance.revocation_reason = "Certificate expired"
    #     instance.revoked_at = timezone.now()
    #     instance.save()
    pass
