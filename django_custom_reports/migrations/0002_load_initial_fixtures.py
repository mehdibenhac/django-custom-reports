from django.db import migrations


def load_fixtures(apps, schema_editor):
    """Load default fixtures during migration."""
    from django.core.management import call_command

    call_command('loaddata', 'default_page_formats', app_label='django_custom_reports')
    call_command('loaddata', 'default_themes', app_label='django_custom_reports')


def unload_fixtures(apps, schema_editor):
    """Remove fixture data on migration rollback."""
    ReportTheme = apps.get_model('django_custom_reports', 'ReportTheme')
    ReportPageFormat = apps.get_model('django_custom_reports', 'ReportPageFormat')

    # Only delete the fixtures we loaded (pk <= 12 for themes, pk <= 10 for formats)
    ReportTheme.objects.filter(pk__lte=12).delete()
    ReportPageFormat.objects.filter(pk__lte=10).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('django_custom_reports', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(load_fixtures, unload_fixtures),
    ]