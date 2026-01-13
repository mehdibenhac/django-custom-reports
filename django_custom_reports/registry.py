# registry.py
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .base import BaseReport


class ReportRegistry:
    """
    In-memory registry for report classes.

    Database records are NOT created during registration.
    Use `sync_to_database()` or the management command to persist.
    """

    def __init__(self):
        self._registry: dict[str, type['BaseReport']] = {}
        self._pending_sync: set[str] = set()

    def register(
            self,
            report_class: type['BaseReport'],
            name: str | None = None
    ) -> None:
        """Register a report class in memory."""
        report_name = name or report_class.__name__

        if not report_name.isidentifier():
            raise ValueError(
                f"Report name '{report_name}' must be a valid Python identifier"
            )

        app_label = report_class._meta.app_label
        full_name = f"{app_label}.{report_name}"

        if full_name in self._registry:
            raise ValueError(f"Report '{full_name}' is already registered")

        self._registry[full_name] = report_class
        self._pending_sync.add(full_name)

    def unregister(self, full_name: str) -> None:
        """Remove a report from the registry."""
        self._registry.pop(full_name, None)
        self._pending_sync.discard(full_name)

    def get(self, full_name: str) -> type['BaseReport']:
        """Retrieve a report class by full name."""
        try:
            return self._registry[full_name]
        except KeyError:
            raise KeyError(f"Report '{full_name}' not found in registry") from None

    def get_all(self) -> dict[str, type['BaseReport']]:
        """Return a copy of all registered reports."""
        return self._registry.copy()

    def is_registered(self, full_name: str) -> bool:
        """Check if a report is registered."""
        return full_name in self._registry

    def sync_to_database(self, force: bool = False) -> dict[str, str]:
        """
        Sync registered reports to the database.

        Creates Report model records for any registered report classes
        that don't already have a database record.

        Args:
            force: If True, update existing records with current metadata

        Returns:
            Dict mapping report names to their sync status
        """
        from .models import Report

        results = {}

        for full_name, report_class in self._registry.items():
            try:
                report_obj, created = Report.objects.get_or_create(
                    name=full_name,
                    defaults={
                        'verbose_name': report_class._meta.verbose_name,
                        'description': getattr(report_class, '__doc__', '') or '',
                    }
                )

                if created:
                    results[full_name] = 'created'
                elif force:
                    # Update metadata from class
                    report_obj.verbose_name = report_class._meta.verbose_name
                    if not report_obj.description:
                        report_obj.description = getattr(report_class, '__doc__', '') or ''
                    report_obj.save()
                    results[full_name] = 'updated'
                else:
                    results[full_name] = 'exists'

                self._pending_sync.discard(full_name)

            except Exception as e:
                results[full_name] = f'error: {str(e)}'

        # Mark any DB records as inactive if their class is no longer registered
        Report.objects.exclude(
            name__in=self._registry.keys()
        ).update(is_active=False)

        return results

    def get_or_create_db_record(self, full_name: str) -> 'Report':
        """
        Get or create the database record for a registered report.

        Used internally when a report needs its DB configuration.
        """
        from .models import Report

        if full_name not in self._registry:
            raise KeyError(f"Report '{full_name}' not found in registry")

        report_class = self._registry[full_name]

        report_obj, _ = Report.objects.get_or_create(
            name=full_name,
            defaults={
                'verbose_name': report_class._meta.verbose_name,
                'description': getattr(report_class, '__doc__', '') or '',
            }
        )

        return report_obj


# Global registry instance
report_registry = ReportRegistry()