from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class ReportMetadata:
    """
    Metadata for reports, injected into HTML meta tags.

    Supports standard HTML meta tags and Open Graph protocol.
    """

    # Document metadata
    title: str = ''
    description: str = ''
    author: str = ''
    keywords: list[str] = field(default_factory=list)

    # Document info
    created_at: datetime | None = None
    modified_at: datetime | None = None

    # Custom metadata (key-value pairs for additional meta tags)
    custom: dict[str, str] = field(default_factory=dict)

    # PDF-specific metadata
    subject: str = ''
    creator: str = 'Django Reports'
    producer: str = 'WeasyPrint'

    def __post_init__(self) -> None:
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.modified_at is None:
            self.modified_at = self.created_at

    def get_html_meta_tags(self) -> list[dict[str, str]]:
        """Generate list of meta tag attributes for HTML rendering."""
        tags = []

        # Standard meta tags
        if self.description:
            tags.append({'name': 'description', 'content': self.description})

        if self.author:
            tags.append({'name': 'author', 'content': self.author})

        if self.keywords:
            tags.append({'name': 'keywords', 'content': ', '.join(self.keywords)})

        if self.created_at:
            tags.append({
                'name': 'dcterms.created',
                'content': self.created_at.isoformat()
            })

        if self.modified_at:
            tags.append({
                'name': 'dcterms.modified',
                'content': self.modified_at.isoformat()
            })

        # Generator
        tags.append({'name': 'generator', 'content': self.creator})

        # Custom metadata
        for name, content in self.custom.items():
            tags.append({'name': name, 'content': content})

        return tags

    def get_pdf_metadata(self) -> dict[str, Any]:
        """Generate metadata dict for PDF generation."""
        metadata = {
            'title': self.title,
            'author': self.author,
            'subject': self.subject,
            'keywords': ', '.join(self.keywords) if self.keywords else '',
            'creator': self.creator,
            'producer': self.producer,
        }

        if self.created_at:
            metadata['created'] = self.created_at
        if self.modified_at:
            metadata['modified'] = self.modified_at

        return {k: v for k, v in metadata.items() if v}