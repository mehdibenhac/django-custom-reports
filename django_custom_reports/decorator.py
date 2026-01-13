from typing import TypeVar, overload

from .registry import report_registry
from .base import BaseReport

R = TypeVar('R', bound=type[BaseReport])


@overload
def register(report_class: R) -> R: ...


@overload
def register(*, name: str) -> callable[[R], R]: ...


def register(
        report_class: R | None = None,
        *,
        name: str | None = None
) -> R | callable[[R], R]:
    """
    Decorator to register a report class.

    Usage:
        @register
        class InvoiceReport(BaseReport):
            ...

        @register(name='CustomName')
        class InvoiceReport(BaseReport):
            ...
    """

    def decorator(cls: R) -> R:
        report_registry.register(cls, name=name)
        return cls

    if report_class is not None:
        return decorator(report_class)
    return decorator
