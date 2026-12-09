"""Works out what an invoice comes to, and what is paid for it. All in `Decimal`."""

from collections.abc import Iterable
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from datagen.models import Discount, Line
from datagen.policy import DAYS_IN_YEAR, RECOVERY_FEE

CENT = Decimal("0.01")


def to_cents(value: Decimal) -> Decimal:
    """Round to the cent, half up."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def net(lines: Iterable[Line]) -> Decimal:
    """The total before VAT."""
    return sum((line.quantity * line.unit_price for line in lines), Decimal("0.00"))


def vat_by_rate(lines: Iterable[Line]) -> dict[Decimal, tuple[Decimal, Decimal]]:
    """For each VAT rate, its base and its VAT rounded to the cent."""
    bases: dict[Decimal, Decimal] = {}
    for line in lines:
        bases[line.vat_rate] = bases.get(line.vat_rate, Decimal("0.00")) + net([line])
    return {rate: (base, to_cents(base * rate / 100)) for rate, base in bases.items()}


def total(lines: Iterable[Line]) -> Decimal:
    """The total with VAT."""
    return sum((base + vat for base, vat in vat_by_rate(lines).values()), Decimal("0.00"))


def amount_due(
    total: Decimal,
    due_date: date,
    discount: Discount | None,
    penalty_rate: Decimal | None,
    paid_on: date,
) -> Decimal:
    """What is paid on `paid_on` for an invoice of `total`, rounded once to the cent."""
    days_late = (paid_on - due_date).days
    if discount and paid_on <= discount.deadline:
        return to_cents(total * (100 - discount.rate) / 100)
    if days_late > 0:
        interest = total * penalty_rate / 100 * days_late / DAYS_IN_YEAR
        return to_cents(total + interest + RECOVERY_FEE)
    return to_cents(total)
