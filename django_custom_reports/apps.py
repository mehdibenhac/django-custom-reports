from django.apps import AppConfig


class DjangoCustomReportsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'django_custom_reports'

    def ready(self) -> None:
        from .autodiscover import autodiscover_reports
        autodiscover_reports()
