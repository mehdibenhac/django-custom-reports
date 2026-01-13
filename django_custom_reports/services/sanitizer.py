import re
from typing import ClassVar


class CSSSanitizer:
    """
    Sanitizes custom CSS to prevent XSS and other attacks.
    Uses allowlist approach for properties and values.
    """

    # Allowed CSS properties (extend as needed)
    ALLOWED_PROPERTIES: ClassVar[set[str]] = {
        # Layout
        'display', 'position', 'top', 'right', 'bottom', 'left',
        'float', 'clear', 'z-index', 'overflow', 'visibility',

        # Box model
        'margin', 'margin-top', 'margin-right', 'margin-bottom', 'margin-left',
        'padding', 'padding-top', 'padding-right', 'padding-bottom', 'padding-left',
        'width', 'height', 'min-width', 'max-width', 'min-height', 'max-height',
        'border', 'border-width', 'border-style', 'border-color', 'border-radius',
        'border-top', 'border-right', 'border-bottom', 'border-left',

        # Typography
        'font', 'font-family', 'font-size', 'font-weight', 'font-style',
        'line-height', 'text-align', 'text-decoration', 'text-transform',
        'letter-spacing', 'word-spacing', 'white-space', 'color',

        # Background
        'background', 'background-color', 'background-image', 'background-position',
        'background-repeat', 'background-size',

        # Tables
        'border-collapse', 'border-spacing', 'table-layout',
        'vertical-align',

        # Flexbox
        'flex', 'flex-direction', 'flex-wrap', 'justify-content',
        'align-items', 'align-content', 'gap',

        # Grid
        'grid', 'grid-template-columns', 'grid-template-rows', 'grid-gap',

        # Print
        'page-break-before', 'page-break-after', 'page-break-inside',
        'break-before', 'break-after', 'break-inside',
    }

    # Patterns that are never allowed
    FORBIDDEN_PATTERNS: ClassVar[list[re.Pattern]] = [
        re.compile(r'javascript:', re.IGNORECASE),
        re.compile(r'expression\s*\(', re.IGNORECASE),
        re.compile(r'behavior\s*:', re.IGNORECASE),
        re.compile(r'-moz-binding', re.IGNORECASE),
        re.compile(r'@import', re.IGNORECASE),
        re.compile(r'@charset', re.IGNORECASE),
    ]

    def sanitize(self, css: str) -> str:
        """
        Sanitize CSS string by removing dangerous content.
        """
        if not css:
            return ''

        # Check for forbidden patterns
        for pattern in self.FORBIDDEN_PATTERNS:
            css = pattern.sub('', css)

        # Parse and filter declarations
        sanitized_rules = []

        # Simple CSS parser for rules
        rule_pattern = re.compile(
            r'([^{]+)\{([^}]*)\}',
            re.MULTILINE | re.DOTALL
        )

        for match in rule_pattern.finditer(css):
            selector = match.group(1).strip()
            declarations = match.group(2)

            # Sanitize selector (basic - no scripts)
            if self._is_safe_selector(selector):
                sanitized_declarations = self._sanitize_declarations(declarations)
                if sanitized_declarations:
                    sanitized_rules.append(
                        f"{selector} {{\n{sanitized_declarations}\n}}"
                    )

        return '\n\n'.join(sanitized_rules)

    def _is_safe_selector(self, selector: str) -> bool:
        """Check if a CSS selector is safe."""
        # Block any selector with suspicious content
        suspicious = ['javascript', 'expression', '<', '>', '&']
        selector_lower = selector.lower()
        return not any(s in selector_lower for s in suspicious)

    def _sanitize_declarations(self, declarations: str) -> str:
        """Sanitize CSS declarations block."""
        sanitized = []

        for declaration in declarations.split(';'):
            declaration = declaration.strip()
            if not declaration:
                continue

            if ': ' not in declaration:
                continue

            prop, _, value = declaration.partition(':')
            prop = prop.strip().lower()
            value = value.strip()

            if prop in self.ALLOWED_PROPERTIES and self._is_safe_value(value):
                sanitized.append(f"    {prop}: {value};")

        return '\n'.join(sanitized)

    def _is_safe_value(self, value: str) -> bool:
        """Check if a CSS value is safe."""
        value_lower = value.lower()

        # Check for forbidden patterns in value
        for pattern in self.FORBIDDEN_PATTERNS:
            if pattern.search(value_lower):
                return False

        # Block url() except for safe protocols
        if 'url(' in value_lower:
            # Only allow data:  URLs for images or no URLs
            url_pattern = re.compile(r'url\s*\(\s*["\']?([^)"\']+)["\']?\s*\)')
            for url_match in url_pattern.finditer(value_lower):
                url = url_match.group(1)
                if not url.startswith('data:image/'):
                    return False

        return True
