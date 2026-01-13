from django.db import models
from django.core.validators import MinValueValidator


class PageFormatManager(models.Manager):
    def get_default(self):
        return self.get(is_default=True)

    def get_by_slug_or_default(self, slug: str | None):
        if slug:
            try:
                return self.get(slug=slug)
            except self.model.DoesNotExist:
                pass
        return self.get_default()


class ReportPageFormat(models.Model):
    """
    Defines page dimensions and margins for printed reports.
    Loaded via fixtures for common formats (A4, Letter, etc.).
    """

    class Unit(models.TextChoices):
        MM = 'mm', 'Millimeters'
        IN = 'in', 'Inches'
        CM = 'cm', 'Centimeters'
        PX = 'px', 'Pixels'

    class Orientation(models.TextChoices):
        PORTRAIT = 'portrait', 'Portrait'
        LANDSCAPE = 'landscape', 'Landscape'

    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)

    width = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    height = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    unit = models.CharField(
        max_length=2,
        choices=Unit.choices,
        default=Unit.MM
    )
    orientation = models.CharField(
        max_length=10,
        choices=Orientation.choices,
        default=Orientation.PORTRAIT
    )

    margin_top = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=20
    )
    margin_right = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=15
    )
    margin_bottom = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=20
    )
    margin_left = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=15
    )

    is_default = models.BooleanField(default=False)

    objects = PageFormatManager()

    class Meta:
        db_table = 'django_reports_page_format'
        verbose_name = 'Page Format'
        verbose_name_plural = 'Page Formats'

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if self.is_default:
            # Ensure only one default exists
            ReportPageFormat.objects.filter(is_default=True).update(is_default=False)
        super().save(*args, **kwargs)

    def get_page_size_css(self) -> str:
        """Return CSS page size value."""
        return f"{self.width}{self.unit} {self.height}{self.unit}"

    def get_margin_css(self) -> str:
        """Return CSS margin value."""
        return (
            f"{self.margin_top}{self.unit} "
            f"{self.margin_right}{self.unit} "
            f"{self.margin_bottom}{self.unit} "
            f"{self.margin_left}{self.unit}"
        )
