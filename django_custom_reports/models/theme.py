from django.db import models
from django.core.validators import RegexValidator

color_validator = RegexValidator(
    regex=r'^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$',
    message='Enter a valid hex color (e.g., #FF5733 or #F53)'
)


class ThemeManager(models.Manager):
    def get_default(self):
        return self.get(is_default=True)

    def get_by_slug_or_default(self, slug: str | None):
        if slug:
            try:
                return self.get(slug=slug)
            except self.model.DoesNotExist:
                pass
        return self.get_default()


class ReportTheme(models.Model):
    """
    Defines visual styling for reports.
    Loaded via fixtures for common themes.
    """

    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)

    # Colors
    primary_color = models.CharField(
        max_length=7,
        default='#2563eb',
        validators=[color_validator]
    )
    secondary_color = models.CharField(
        max_length=7,
        default='#64748b',
        validators=[color_validator]
    )
    background_color = models.CharField(
        max_length=7,
        default='#ffffff',
        validators=[color_validator]
    )
    text_color = models.CharField(
        max_length=7,
        default='#1e293b',
        validators=[color_validator]
    )
    border_color = models.CharField(
        max_length=7,
        default='#e2e8f0',
        validators=[color_validator]
    )

    # Typography
    font_family = models.CharField(
        max_length=200,
        default='"Inter", "Helvetica Neue", Arial, sans-serif'
    )
    heading_font_family = models.CharField(
        max_length=200,
        default='"Inter", "Helvetica Neue", Arial, sans-serif'
    )
    font_size_base = models.CharField(
        max_length=20,
        default='12pt'
    )
    line_height = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=1.5
    )

    # Custom CSS for further customization
    custom_css = models.TextField(
        blank=True,
        default='',
        help_text='Additional CSS.  Will be sanitized before rendering.'
    )

    is_default = models.BooleanField(default=False)

    objects = ThemeManager()

    class Meta:
        db_table = 'django_reports_theme'
        verbose_name = 'Report Theme'
        verbose_name_plural = 'Report Themes'

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if self.is_default:
            ReportTheme.objects.filter(is_default=True).update(is_default=False)
        super().save(*args, **kwargs)

    def get_css_variables(self) -> dict[str, str]:
        """Return theme properties as CSS custom properties."""
        return {
            '--report-primary-color': self.primary_color,
            '--report-secondary-color': self.secondary_color,
            '--report-background-color': self.background_color,
            '--report-text-color': self.text_color,
            '--report-border-color': self.border_color,
            '--report-font-family': self.font_family,
            '--report-heading-font-family': self.heading_font_family,
            '--report-font-size-base': self.font_size_base,
            '--report-line-height': str(self.line_height),
        }
