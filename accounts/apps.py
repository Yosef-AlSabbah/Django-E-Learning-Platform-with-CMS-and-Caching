from django.apps import AppConfig, apps
from django.db.models.signals import post_migrate


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'

    def ready(self):
        from . import signals  # noqa: F401
        from .instructors import create_instructor_group

        # Django only sends this signal for apps with models; groups belong to auth.
        post_migrate.connect(create_instructor_group, sender=apps.get_app_config('auth'))
