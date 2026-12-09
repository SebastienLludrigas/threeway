"""Numbers and dates as a French document writes them."""

from datetime import date
from decimal import Decimal


def number(value: Decimal) -> str:
    """`Decimal("13108.20")` as `13 108,20`."""
    return f"{value:,}".replace(",", " ").replace(".", ",")


def day(value: date) -> str:
    """A date as `30/11/2026`."""
    return value.strftime("%d/%m/%Y")


def grouped(identifier: str, size: int) -> str:
    """An IBAN or a SIREN in groups of `size` characters."""
    return " ".join(identifier[i : i + size] for i in range(0, len(identifier), size))
