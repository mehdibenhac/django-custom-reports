# autodiscover.py
from importlib import import_module

from django.apps import apps
from django.utils.module_loading import module_has_submodule


def autodiscover_reports() -> None:
    """
    Auto-discover reports. py modules in installed apps.
    Similar to Django's admin autodiscover.
    """
    for app_config in apps.get_app_configs():
        # Try to import reports module
        if module_has_submodule(app_config.module, 'reports'):
            import_module(f'{app_config.name}.reports')
