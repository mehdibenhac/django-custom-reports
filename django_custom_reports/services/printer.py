from pathlib import Path
from typing import Any

from ..registry import report_registry


class ReportPrinter:
    """
    Service for printing reports by name.

    Usage:
        from django_custom_reports import ReportPrinter

        printer = ReportPrinter()

        # Render to HTML (with embedded CSS)
        html = printer. render('invoices.InvoiceReport', invoice_id=123)

        # Render to PDF (using WeasyPrint with separate stylesheets)
        pdf_bytes = printer.render_pdf('invoices.InvoiceReport', invoice_id=123)

        # Save to file
        printer.render_to_file(
            'invoices.InvoiceReport',
            '/path/to/output.pdf',
            invoice_id=123
        )
    """

    def __init__(self, pdf_backend: str = 'weasyprint') -> None:
        self._pdf_backend = pdf_backend

    def _get_report_instance(self, report_name: str, **kwargs: Any):
        """Get instantiated report by name."""
        report_class = report_registry.get(report_name)
        return report_class(**kwargs)

    def render(self, report_name: str, **kwargs: Any) -> str:
        """
        Render a report to HTML string with embedded CSS.

        Suitable for standalone HTML viewing or non-WeasyPrint PDF generation.
        """
        report = self._get_report_instance(report_name, **kwargs)
        return report.render()

    def render_pdf(self, report_name: str, **kwargs: Any) -> bytes:
        """
        Render a report to PDF bytes.

        Uses WeasyPrint with separate stylesheet objects for optimal rendering.
        """
        report = self._get_report_instance(report_name, **kwargs)

        # Get HTML without embedded CSS
        html = report.render_html()

        # Get CSS as separate stylesheets
        stylesheets = report.get_stylesheets()

        # Get PDF metadata
        metadata = report.metadata.get_pdf_metadata()

        return self._convert_to_pdf(html, stylesheets, metadata)

    def render_to_file(
            self,
            report_name: str,
            output_path: str | Path,
            **kwargs: Any
    ) -> Path:
        """Render a report to a file."""
        output_path = Path(output_path)
        suffix = output_path.suffix.lower()

        if suffix == '.html':
            content = self.render(report_name, **kwargs)
            output_path.write_text(content, encoding='utf-8')
        elif suffix == '.pdf':
            content = self.render_pdf(report_name, **kwargs)
            output_path.write_bytes(content)
        else:
            raise ValueError(f"Unsupported output format: {suffix}")

        return output_path

    def _convert_to_pdf(
            self,
            html: str,
            stylesheets: list[str],
            metadata: dict[str, Any]
    ) -> bytes:
        """Convert HTML to PDF using WeasyPrint with separate stylesheets."""
        if self._pdf_backend == 'weasyprint':
            try:
                from weasyprint import HTML, CSS

                # Create stylesheet objects from rendered CSS strings
                css_objects = [CSS(string=css) for css in stylesheets]

                # Create HTML document
                html_doc = HTML(string=html)

                # Render to PDF with stylesheets and metadata
                return html_doc.write_pdf(
                    stylesheets=css_objects,
                    metadata=metadata
                )
            except ImportError:
                raise ImportError(
                    "weasyprint is required for PDF generation. "
                    "Install it with: pip install weasyprint"
                )
        elif self._pdf_backend == 'xhtml2pdf':
            # xhtml2pdf doesn't support separate stylesheets as elegantly
            # Fall back to embedded CSS
            try:
                from io import BytesIO
                from xhtml2pdf import pisa

                # Embed CSS in HTML for xhtml2pdf
                embedded_css = '\n'.join(stylesheets)
                full_html = f"<style>{embedded_css}</style>{html}"

                buffer = BytesIO()
                pisa.CreatePDF(full_html, dest=buffer)
                return buffer.getvalue()
            except ImportError:
                raise ImportError(
                    "xhtml2pdf is required for PDF generation. "
                    "Install it with:  pip install xhtml2pdf"
                )
        else:
            raise ValueError(f"Unknown PDF backend: {self._pdf_backend}")