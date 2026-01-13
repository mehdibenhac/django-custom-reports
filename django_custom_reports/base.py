# base.py
from abc import ABC
from dataclasses import dataclass
from typing import Any, ClassVar

from django.template.loader import render_to_string

from .models import ReportTheme, ReportPageFormat, Report
from .metadata import ReportMetadata
from .services.css_renderer import CSSRenderer


@dataclass(frozen=True)
class ReportOptions:
    """Immutable configuration container for reports."""
    app_label: str
    template_name: str
    verbose_name: str = ''
    theme: str | None = None
    page_format: str | None = None
    css_template: str | None = None  # NEW: Optional report-specific CSS template
    custom_css: str = ''


class BaseReportContext:
    """
    Base class for report data context.

    Override to customize how data is loaded and prepared for templates.
    """

    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = kwargs

    def get_context_data(self) -> dict[str, Any]:
        """Return context data for the report template."""
        return {}

    def get_metadata(self) -> ReportMetadata:
        """
        Return metadata for the report.

        Override to provide custom metadata based on context data.

        Usage:
            def get_metadata(self) -> ReportMetadata:
                invoice = self.kwargs.get('invoice')
                return ReportMetadata(
                    title=f'Invoice #{invoice.number}',
                    description=f'Invoice for {invoice.customer. name}',
                    author=invoice.company.name,
                    keywords=['invoice', 'billing', invoice.customer.name],
                    custom={
                        'invoice-number': invoice.number,
                        'customer-id': str(invoice.customer.id),
                    }
                )
        """
        return ReportMetadata()


class BaseReport(ABC):
    """
    Base class for all reports.

    Python handles the data, templates handle the structure.
    CSS templates handle the styling with dynamic values.

    Usage:
        # In your_app/reports. py
        from django_custom_reports import BaseReport, BaseReportContext, register

        class InvoiceReportContext(BaseReportContext):
            def get_context_data(self):
                invoice = Invoice.objects.get(pk=self.kwargs['invoice_id'])
                return {
                    'invoice': invoice,
                    'items': invoice. items.all(),
                }

            def get_metadata(self) -> ReportMetadata:
                invoice = Invoice.objects.get(pk=self.kwargs['invoice_id'])
                return ReportMetadata(
                    title=f'Invoice #{invoice.number}',
                    author='My Company',
                    description=f'Invoice for {invoice. customer.name}',
                )

        @register
        class InvoiceReport(BaseReport):
            context_class = InvoiceReportContext

            class Meta:
                app_label = 'invoices'
                template_name = 'invoices/reports/invoice. html'
                css_template = 'invoices/css/invoice.css'  # Optional
                verbose_name = 'Invoice Report'
                theme = 'professional'
                page_format = 'a4'
    """

    context_class: ClassVar[type[BaseReportContext]] = BaseReportContext
    _meta: ClassVar[ReportOptions]

    # Base CSS template provided by the framework
    BASE_CSS_TEMPLATE: ClassVar[str] = 'django_custom_reports/css/base_report.css'

    class Meta:
        app_label: str = ''
        template_name: str = ''
        css_template: str | None = None
        verbose_name: str = ''
        theme: str | None = None
        page_format: str | None = None
        custom_css: str = ''

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)

        if cls.__name__ == 'BaseReport':
            return

        meta = getattr(cls, 'Meta', None)
        if meta is None:
            raise ValueError(f"{cls.__name__} must define a Meta class")

        app_label = getattr(meta, 'app_label', '')
        if not app_label:
            raise ValueError(f"{cls.__name__}.Meta.app_label is required")

        template_name = getattr(meta, 'template_name', '')
        if not template_name:
            raise ValueError(f"{cls.__name__}.Meta.template_name is required")

        cls._meta = ReportOptions(
            app_label=app_label,
            template_name=template_name,
            css_template=getattr(meta, 'css_template', None),
            verbose_name=getattr(meta, 'verbose_name', cls.__name__),
            theme=getattr(meta, 'theme', None),
            page_format=getattr(meta, 'page_format', None),
            custom_css=getattr(meta, 'custom_css', ''),
        )

    def __init__(self, **kwargs: Any) -> None:
        self._kwargs = kwargs
        self._context = self.context_class(**kwargs)
        self._theme: ReportTheme | None = None
        self._page_format: ReportPageFormat | None = None
        self._db_report: Report | None = None
        self._css_renderer = CSSRenderer()
        self._metadata: ReportMetadata | None = None

    @property
    def theme(self) -> ReportTheme:
        """Lazy-load theme, checking for DB override."""
        if self._theme is None:
            db_override = self._get_db_report()
            if db_override and db_override.theme:
                self._theme = db_override.theme
            else:
                self._theme = ReportTheme.objects.get_by_slug_or_default(
                    self._meta.theme
                )
        return self._theme

    @property
    def page_format(self) -> ReportPageFormat:
        """Lazy-load page format, checking for DB override."""
        if self._page_format is None:
            db_override = self._get_db_report()
            if db_override and db_override.page_format:
                self._page_format = db_override.page_format
            else:
                self._page_format = ReportPageFormat.objects.get_by_slug_or_default(
                    self._meta.page_format
                )
        return self._page_format

    @property
    def metadata(self) -> ReportMetadata:
        """Get report metadata, with defaults from Meta class."""
        if self._metadata is None:
            self._metadata = self._context.get_metadata()

            # Apply defaults from Meta if not set
            if not self._metadata.title:
                self._metadata = ReportMetadata(
                    title=self._meta.verbose_name,
                    description=self._metadata.description,
                    author=self._metadata.author,
                    keywords=self._metadata.keywords,
                    created_at=self._metadata.created_at,
                    modified_at=self._metadata.modified_at,
                    custom=self._metadata.custom,
                    subject=self._metadata.subject,
                    creator=self._metadata.creator,
                    producer=self._metadata.producer,
                )
        return self._metadata

    def _get_db_report(self) -> Report | None:
        """Get database report record if exists."""
        if self._db_report is None:
            from .registry import report_registry

            full_name = f"{self._meta.app_label}.{self.__class__.__name__}"

            try:
                self._db_report = report_registry.get_or_create_db_record(full_name)
            except Exception:
                # Fail gracefully - DB might not be ready (e.g., during migrations)
                pass

        return self._db_report

    def get_css_context(self) -> dict[str, Any]:
        """
        Build context for CSS template rendering.

        Provides all variables needed for CSS templates.
        """
        return {
            'theme': self.theme,
            'page_format': self.page_format,
            'report_meta': self._meta,
            # Convenience shortcuts for common CSS values
            'colors': {
                'primary': self.theme.primary_color,
                'secondary': self.theme.secondary_color,
                'background': self.theme.background_color,
                'text': self.theme.text_color,
                'border': self.theme.border_color,
            },
            'typography': {
                'font_family': self.theme.font_family,
                'heading_font_family': self.theme.heading_font_family,
                'font_size_base': self.theme.font_size_base,
                'line_height': self.theme.line_height,
            },
            'page': {
                'width': self.page_format.width,
                'height': self.page_format.height,
                'unit': self.page_format.unit,
                'margin_top': self.page_format.margin_top,
                'margin_right': self.page_format.margin_right,
                'margin_bottom': self.page_format.margin_bottom,
                'margin_left': self.page_format.margin_left,
            },
        }

    def get_stylesheets(self) -> list[str]:
        """
        Render all CSS templates and return as list of strings.

        For use with WeasyPrint's stylesheet parameter.
        """
        css_context = self.get_css_context()

        # Get custom CSS from database
        db_report = self._get_db_report()
        db_custom_css = db_report.custom_css if db_report else ''

        # Combine all custom CSS sources
        all_custom_css = '\n'.join(filter(None, [
            self._meta.custom_css,
            db_custom_css,
        ]))

        return self._css_renderer.render_combined(
            base_template=self.BASE_CSS_TEMPLATE,
            theme_css=self.theme.custom_css,
            report_css=self._meta.css_template,
            custom_css=all_custom_css,
            context=css_context,
        )

    def get_template_context(self) -> dict[str, Any]:
        """Build complete template context for HTML rendering."""
        context = self._context.get_context_data()

        context.update({
            'report_meta': self._meta,
            'metadata': self.metadata,
            'meta_tags': self.metadata.get_html_meta_tags(),
            'theme': self.theme,
            'page_format': self.page_format,
        })

        return context

    def render_html(self) -> str:
        """Render the report HTML (without embedded CSS for WeasyPrint)."""
        return render_to_string(
            self._meta.template_name,
            self.get_template_context()
        )

    def render(self) -> str:
        """
        Render complete HTML with embedded CSS.

        For standalone HTML output (not using WeasyPrint).
        """
        context = self.get_template_context()
        context['embedded_css'] = '\n'.join(self.get_stylesheets())
        return render_to_string(
            self._meta.template_name,
            context
        )