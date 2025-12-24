from django.apps import AppConfig


class EventingConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "eventing"

    def ready(self):
        # Import to register handlers and signals
        from . import registry  # noqa: F401
        from . import user_signals  # noqa: F401
