from django.apps import AppConfig


class OrganizationConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'src.services.organization'

    def ready(self):
        # Import signals here to avoid circular import issues
        import src.services.organization.signals
