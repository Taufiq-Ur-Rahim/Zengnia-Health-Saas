from django.apps import AppConfig


class StripeConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'src.apps.stripe'

    def ready(self):
        import src.apps.stripe.signals
