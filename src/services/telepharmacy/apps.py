from django.apps import AppConfig


class PharmacyConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'src.services.telepharmacy'

    def ready(self):
        from . import signals