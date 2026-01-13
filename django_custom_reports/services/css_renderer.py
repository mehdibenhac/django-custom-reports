from typing import Any

from django.template import Template, Context
from django.template.loader import render_to_string

from .sanitizer import CSSSanitizer


class CSSRenderer:
    """
    Renders CSS templates with context data.

    CSS files are treated as Django templates, allowing:
    - Theme variables injection
    - Dynamic calculations
    - Conditional styles

    Usage:
        renderer = CSSRenderer()

        # Render a CSS template file
        css = renderer.render_template(
            'invoices/css/invoice.css',
            {'theme': theme, 'page_format': page_format}
        )

        # Render a CSS string (e.g., custom_css from database)
        css = renderer.render_string(
            custom_css_content,
            {'primary_color': '#ff0000'}
        )
    """

    def __init__(self, sanitizer: CSSSanitizer | None = None) -> None:
        self._sanitizer = sanitizer or CSSSanitizer()

    def render_template(
            self,
            template_name: str,
            context: dict[str, Any],
            sanitize: bool = False
    ) -> str:
        """
        Render a CSS template file.

        Args:
            template_name: Path to the CSS template (e.g., 'app/css/report.css')
            context: Context data for template rendering
            sanitize: Whether to sanitize the output (for user-provided templates)

        Returns:
            Rendered CSS string
        """
        css = render_to_string(template_name, context)

        if sanitize:
            css = self._sanitizer.sanitize(css)

        return css

    def render_string(
            self,
            css_source: str,
            context: dict[str, Any],
            sanitize: bool = True
    ) -> str:
        """
        Render a CSS string as a template.

        Used for custom_css fields from the database.
        Always sanitized by default for security.

        Args:
            css_source: CSS string potentially containing template tags
            context: Context data for template rendering
            sanitize: Whether to sanitize the output (default: True)

        Returns:
            Rendered and optionally sanitized CSS string
        """
        if not css_source:
            return ''

        template = Template(css_source)
        css = template.render(Context(context))

        if sanitize:
            css = self._sanitizer.sanitize(css)

        return css

    def render_combined(
            self,
            base_template: str,
            theme_css: str,
            report_css: str | None,
            custom_css: str,
            context: dict[str, Any]
    ) -> list[str]:
        """
        Render all CSS sources in order.

        Returns a list of rendered CSS strings for WeasyPrint stylesheets.
        Order matters: base -> theme -> report -> custom

        Args:
            base_template: Base CSS template name
            theme_css: Theme's custom CSS (from database)
            report_css: Report-specific CSS template name (optional)
            custom_css: User custom CSS (from database)
            context: Context data for all templates

        Returns:
            List of rendered CSS strings
        """
        stylesheets = []

        # 1. Base framework CSS (always trusted)
        base_css = self.render_template(base_template, context, sanitize=False)
        stylesheets.append(base_css)

        # 2. Theme custom CSS (from database, needs sanitization)
        if theme_css:
            rendered_theme_css = self.render_string(theme_css, context, sanitize=True)
            if rendered_theme_css:
                stylesheets.append(rendered_theme_css)

        # 3. Report-specific CSS template (trusted template file)
        if report_css:
            report_css_rendered = self.render_template(report_css, context, sanitize=False)
            stylesheets.append(report_css_rendered)

        # 4. Custom CSS overrides (from database, needs sanitization)
        if custom_css:
            rendered_custom_css = self.render_string(custom_css, context, sanitize=True)
            if rendered_custom_css:
                stylesheets.append(rendered_custom_css)

        return stylesheets