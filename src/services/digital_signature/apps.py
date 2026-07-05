from django.apps import AppConfig


class DigitalSignatureConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'src.services.digital_signature'

    def ready(self):
        import src.services.digital_signature.signals
