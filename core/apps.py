from django.apps import AppConfig
from django.db.models.signals import post_migrate


def _create_service_account(sender, **kwargs):
    from core.service_account import ensure_service_account

    ensure_service_account()


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"

    def ready(self):
        post_migrate.connect(_create_service_account, sender=self)
