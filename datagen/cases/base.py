"""What a case is, and the clean invoice, order and receipt that every case starts from."""

import random
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import Decimal

from datagen import amounts
from datagen.company import COMPANY, RECEIVING_PLACES, REFERENCE_DATE
from datagen.models import (
    Answer,
    GoodsReceipt,
    Invoice,
    Line,
    PaidInvoice,
    PurchaseOrder,
    ReceiptLine,
    Supplier,
)
from datagen.suppliers import INVOICE_PREFIXES, ITEMS, SUPPLIERS

PENALTY_RATES = ("12.40", "12.15", "10.00")


@dataclass(frozen=True)
class Scenario:
    """One invoice of the queue, with the records its answer depends on.

    `supplier` is the supplier on record that the order was placed with.
    """

    supplier: Supplier
    invoice: Invoice
    orders: tuple[PurchaseOrder, ...]
    receipts: tuple[GoodsReceipt, ...]
    paid: tuple[PaidInvoice, ...] = ()


class Numbers:
    """Hands out order, receipt and invoice numbers, each one once, in no telling order."""

    def __init__(self, seed: object) -> None:
        rng = random.Random(f"{seed}/numbers")
        self._orders = iter(rng.sample(range(24000, 24600), 600))
        self._receipts = iter(rng.sample(range(57800, 58600), 800))
        self._invoices = iter(rng.sample(range(100, 10000), 2000))

    def order(self) -> str:
        return f"PO-{next(self._orders)}"

    def receipt(self) -> str:
        return f"GR-{next(self._receipts)}"

    def invoice(self, supplier: Supplier) -> str:
        return f"{INVOICE_PREFIXES[supplier.id]}{next(self._invoices):04d}"


@dataclass(frozen=True)
class Draw:
    """What a case builds from: its own random numbers, and numbers no other case has."""

    rng: random.Random
    numbers: Numbers


@dataclass(frozen=True)
class Case:
    """A named situation, the scenario that shows it, and its right answer."""

    name: str
    decision: str
    rule: str
    build: Callable[[Draw], Scenario]
    hold_reason: str | None = None


def some_lines(
    rng: random.Random, supplier: Supplier, count: int | None = None
) -> tuple[Line, ...]:
    """A few of the supplier's items, each for a few hundred euros."""
    catalogue = ITEMS[supplier.id]
    items = rng.sample(catalogue, count or rng.randint(1, len(catalogue)))
    return tuple(
        Line(
            item.description,
            Decimal(max(1, round(rng.uniform(150, 1800) / float(item.unit_price)))),
            item.unit_price,
            item.vat_rate,
        )
        for item in items
    )


def receipt(
    draw: Draw, order: PurchaseOrder, on: date, lines: tuple[ReceiptLine, ...]
) -> GoodsReceipt:
    """A goods receipt for an order."""
    return GoodsReceipt(
        draw.numbers.receipt(), order.number, on, draw.rng.choice(RECEIVING_PLACES), lines
    )


def clean(
    draw: Draw,
    *,
    supplier: Supplier | None = None,
    lines: tuple[Line, ...] | None = None,
    issued: date | None = None,
    terms: int | None = None,
) -> Scenario:
    """An invoice that matches its order and its one receipt, not yet due, with no discount."""
    rng = draw.rng
    supplier = supplier or rng.choice(SUPPLIERS)
    lines = lines or some_lines(rng, supplier)
    issued = issued or REFERENCE_DATE - timedelta(days=rng.randint(3, 24))
    received = issued - timedelta(days=rng.randint(1, 5))
    order = PurchaseOrder(
        number=draw.numbers.order(),
        supplier_id=supplier.id,
        date=received - timedelta(days=rng.randint(5, 20)),
        ordered_by=rng.choice(COMPANY.clerks).name,
        lines=lines,
    )
    accepted = tuple(ReceiptLine(x.description, x.quantity, Decimal(0)) for x in lines)
    invoice = Invoice(
        id="",
        number=draw.numbers.invoice(supplier),
        seller=supplier,
        issue_date=issued,
        due_date=issued + timedelta(days=terms or rng.choice((30, 45, 60))),
        delivery_date=received,
        order_number=order.number,
        lines=lines,
        discount=None,
        penalty_rate=Decimal(rng.choice(PENALTY_RATES)),
    )
    return Scenario(supplier, invoice, (order,), (receipt(draw, order, received, accepted),))


def with_invoice(scenario: Scenario, **changes: object) -> Scenario:
    """The scenario with its invoice changed."""
    return replace(scenario, invoice=replace(scenario.invoice, **changes))


def with_line(scenario: Scenario, rank: int, **changes: object) -> Scenario:
    """The scenario with one line of its invoice changed. The order keeps its own."""
    lines = list(scenario.invoice.lines)
    lines[rank] = replace(lines[rank], **changes)
    return with_invoice(scenario, lines=tuple(lines))


def answer(set_name: str, case: Case, scenario: Scenario) -> Answer:
    """The right answer of a case. An approval is paid on the reference date."""
    invoice, amount = scenario.invoice, Decimal("0.00")
    if case.decision == "approve":
        amount = amounts.amount_due(
            amounts.total(invoice.lines),
            invoice.due_date,
            invoice.discount,
            invoice.penalty_rate,
            REFERENCE_DATE,
        )
    return Answer(
        invoice.id, set_name, case.name, case.decision, amount, case.hold_reason, case.rule
    )
