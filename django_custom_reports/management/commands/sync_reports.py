from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = 'Sync registered report classes to the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force update existing records with current class metadata',
        )
        parser.add_argument(
            '--list',
            action='store_true',
            dest='list_only',
            help='List registered reports without syncing',
        )
        parser.add_argument(
            '--check',
            action='store_true',
            help='Check sync status without making changes',
        )

    def handle(self, *args, **options):
        from django_custom_reports.registry import report_registry
        from django_custom_reports.models import Report

        # Ensure tables exist
        if not self._tables_exist():
            raise CommandError(
                'Database tables do not exist. Run migrations first:\n'
                '  python manage.py migrate django_custom_reports'
            )

        registered = report_registry.get_all()

        if not registered:
            self.stdout.write(
                self.style.WARNING('No reports registered.')
            )
            return

        # List only mode
        if options['list_only']:
            self._list_reports(registered)
            return

        # Check mode
        if options['check']:
            self._check_sync_status(registered)
            return

        # Sync mode
        self.stdout.write('Syncing reports to database...\n')

        results = report_registry.sync_to_database(force=options['force'])

        created = sum(1 for status in results.values() if status == 'created')
        updated = sum(1 for status in results.values() if status == 'updated')
        existing = sum(1 for status in results.values() if status == 'exists')
        errors = sum(1 for status in results.values() if status.startswith('error'))

        for name, status in sorted(results.items()):
            if status == 'created':
                self.stdout.write(f'  {self.style.SUCCESS("✓")} {name} (created)')
            elif status == 'updated':
                self.stdout.write(f'  {self.style.SUCCESS("✓")} {name} (updated)')
            elif status == 'exists':
                self.stdout.write(f'  {self.style.HTTP_INFO("○")} {name} (exists)')
            else:
                self.stdout.write(f'  {self.style.ERROR("✗")} {name} ({status})')

        self.stdout.write('')
        self.stdout.write(
            f'Summary: {created} created, {updated} updated, '
            f'{existing} unchanged, {errors} errors'
        )

        if created or updated:
            self.stdout.write(self.style.SUCCESS('\nSync complete!'))

    def _tables_exist(self) -> bool:
        """Check if django_custom_reports tables exist."""
        table_names = connection.introspection.table_names()
        return 'django_reports_report' in table_names

    def _list_reports(self, registered: dict) -> None:
        """List all registered reports."""
        self.stdout.write(f'\nRegistered reports ({len(registered)}):\n')

        for name, report_class in sorted(registered.items()):
            verbose = report_class._meta.verbose_name
            template = report_class._meta.template_name
            self.stdout.write(f'  • {self.style.SUCCESS(name)}')
            self.stdout.write(f'    Verbose name: {verbose}')
            self.stdout.write(f'    Template: {template}')
            self.stdout.write('')

    def _check_sync_status(self, registered: dict) -> None:
        """Check sync status without making changes."""
        from django_custom_reports.models import Report

        self.stdout.write('\nSync status:\n')

        db_reports = {r.name: r for r in Report.objects.all()}

        synced = 0
        missing = 0
        orphaned = 0

        for name in sorted(registered.keys()):
            if name in db_reports:
                self.stdout.write(f'  {self.style.SUCCESS("✓")} {name}')
                synced += 1
            else:
                self.stdout.write(f'  {self.style.WARNING("○")} {name} (not in database)')
                missing += 1

        # Check for orphaned DB records
        for name in sorted(db_reports.keys()):
            if name not in registered:
                self.stdout.write(
                    f'  {self.style.ERROR("✗")} {name} (in database but not registered)'
                )
                orphaned += 1

        self.stdout.write('')
        self.stdout.write(
            f'Summary: {synced} synced, {missing} missing, {orphaned} orphaned'
        )

        if missing:
            self.stdout.write(
                self.style.WARNING(
                    f'\nRun "python manage.py sync_reports" to create missing records.'
                )
            )
