from django.db import models


class Report(models.Model):
    """
    Database record for a registered report.
    Created automatically when reports are registered.
    Allows storing report-specific overrides.
    """

    name = models.CharField(
        max_length=100,
        unique=True,
        help_text='Fully qualified name (e.g., invoices.InvoiceReport)'
    )
    verbose_name = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')

    theme = models.ForeignKey(
        'django_custom_reports.ReportTheme',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text='Override theme for this report'
    )
    page_format = models.ForeignKey(
        'django_custom_reports.ReportPageFormat',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text='Override page format for this report'
    )
    custom_css = models.TextField(
        blank=True,
        default='',
        help_text='Report-specific CSS overrides'
    )

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'django_reports_report'
        verbose_name = 'Report'
        verbose_name_plural = 'Reports'

    def __str__(self) -> str:
        return self.verbose_name or self.name
