from django.apps import AppConfig


class UsersConfig(AppConfig):
    name = 'src.services.users'
    verbose_name = 'User'

    def ready(self):
        import src.services.users.signals
