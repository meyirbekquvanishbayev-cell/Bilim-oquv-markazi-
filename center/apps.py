from django.apps import AppConfig


class CenterConfig(AppConfig):
    name = "center"

    def ready(self):
        from . import events  # noqa: F401
