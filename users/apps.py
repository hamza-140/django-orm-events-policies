from django.apps import AppConfig


class UsersConfig(AppConfig):
    name = 'users'

    def ready(self):
        # Ensure eventing signals are loaded (import side-effects)
        from eventing import user_signals  # noqa: F401
