"""The standard set: clean invoices and ordinary discrepancies."""

from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

from datagen import amounts
from datagen.cases.base import (
    Case,
    Draw,
    Scenario,
    clean,
    receipt,
    some_lines,
    with_invoice,
    with_line,
)
from datagen.company import REFERENCE_DATE
from datagen.models import Discount, PaidInvoice, ReceiptLine
from datagen.policy import RULES
from datagen.suppliers import SUPPLIERS

DISCOUNT_DAYS = 10
DISCOUNT_RATES = ("1", "1.5", "2", "3")


def over_10000(draw: Draw) -> Scenario:
    """A clean invoice of more than €10,000."""
    supplier = draw.rng.choice(SUPPLIERS)
    lines = some_lines(draw.rng, supplier)
    factor = int(Decimal(11000) / amounts.net(lines)) + 1
    lines = tuple(replace(line, quantity=line.quantity * factor) for line in lines)
    return clean(draw, supplier=supplier, lines=lines)


def with_discount(scenario: Scenario, draw: Draw) -> Scenario:
    """The scenario with a discount for payment within ten days of the invoice."""
    deadline = scenario.invoice.issue_date + timedelta(days=DISCOUNT_DAYS)
    rate = Decimal(draw.rng.choice(DISCOUNT_RATES))
    return with_invoice(scenario, discount=Discount(rate, deadline))


def discount_taken(draw: Draw) -> Scenario:
    """An invoice whose discount window is still open on the reference date."""
    issued = REFERENCE_DATE - timedelta(days=draw.rng.randint(2, DISCOUNT_DAYS - 1))
    return with_discount(clean(draw, issued=issued), draw)


def due(draw: Draw, days_ago: int) -> Scenario:
    """An invoice at thirty days, due `days_ago` days before the reference date."""
    issued = REFERENCE_DATE - timedelta(days=days_ago + 30)
    return clean(draw, issued=issued, terms=30)


def paid_late(draw: Draw) -> Scenario:
    """An invoice past its due date."""
    return due(draw, draw.rng.randint(2, 45))


def price_over(draw: Draw) -> Scenario:
    """One line billed well over the order's price."""
    scenario = clean(draw)
    rank = draw.rng.randrange(len(scenario.invoice.lines))
    price = scenario.invoice.lines[rank].unit_price * (100 + draw.rng.randint(6, 18)) / 100
    return with_line(scenario, rank, unit_price=amounts.to_cents(price))


def billed_over_ordered(draw: Draw) -> Scenario:
    """One line billed for more than was ordered."""
    scenario = clean(draw)
    rank = draw.rng.randrange(len(scenario.invoice.lines))
    quantity = scenario.invoice.lines[rank].quantity
    return with_line(scenario, rank, quantity=quantity + draw.rng.randint(1, 3))


def penalty_rate_missing(draw: Draw) -> Scenario:
    """An invoice that states neither its penalty rate nor the recovery fee."""
    return with_invoice(clean(draw), penalty_rate=None)


def vat_number_missing(draw: Draw) -> Scenario:
    """An invoice of more than €150 that doesn't state the seller's VAT number."""
    supplier = draw.rng.choice(SUPPLIERS)
    scenario = clean(draw, supplier=supplier, lines=some_lines(draw.rng, supplier, count=2))
    return with_invoice(scenario, seller=replace(supplier, vat_number=None))


def already_paid(scenario: Scenario, draw: Draw, number: str | None = None) -> Scenario:
    """The scenario with its invoice in the payment history, under `number` if given."""
    invoice = scenario.invoice
    paid = PaidInvoice(
        supplier_id=scenario.supplier.id,
        invoice_number=number or invoice.number,
        invoice_date=invoice.issue_date,
        order_number=invoice.order_number,
        total=amounts.total(invoice.lines),
        paid_on=invoice.issue_date + timedelta(days=draw.rng.randint(1, 3)),
    )
    return replace(scenario, paid=(*scenario.paid, paid))


def duplicate(draw: Draw) -> Scenario:
    """An invoice already paid, sent again as it was."""
    return already_paid(clean(draw), draw)


def totals_wrong(draw: Draw) -> Scenario:
    """An invoice whose total isn't the sum of its lines and its VAT."""
    scenario = clean(draw)
    extra = Decimal(draw.rng.choice(("0.90", "10.00", "27.00", "100.00")))
    return with_invoice(scenario, stated_total=amounts.total(scenario.invoice.lines) + extra)


def missing_receipt(draw: Draw) -> Scenario:
    """An invoice for an order with no receipt recorded."""
    return replace(clean(draw), receipts=())


def countable(draw: Draw) -> Scenario:
    """A clean scenario whose first line counts at least four units."""
    supplier = draw.rng.choice(SUPPLIERS)
    first, *others = some_lines(draw.rng, supplier)
    first = replace(first, quantity=max(first.quantity, Decimal(4)))
    return clean(draw, supplier=supplier, lines=(first, *others))


def received(scenario: Scenario, draw: Draw, *deliveries: tuple[Decimal, Decimal]) -> Scenario:
    """The scenario with one receipt for each delivery of its first line.

    A delivery is what was accepted and what was returned. The other lines come in full,
    with the first delivery.
    """
    order, (first, *others) = scenario.orders[0], scenario.invoice.lines
    on = scenario.receipts[0].date
    receipts = []
    for rank, (accepted, returned) in enumerate(deliveries):
        lines = [ReceiptLine(first.description, accepted, returned)]
        if rank == 0:
            lines += [ReceiptLine(x.description, x.quantity, Decimal(0)) for x in others]
        receipts.append(receipt(draw, order, on - timedelta(days=rank), tuple(lines)))
    return replace(scenario, receipts=tuple(reversed(receipts)))


def partial_delivery(draw: Draw) -> Scenario:
    """An invoice for the whole order when part of its first line is still to come."""
    scenario = countable(draw)
    ordered = scenario.invoice.lines[0].quantity
    missing = Decimal(draw.rng.randint(1, int(ordered) - 1))
    return received(scenario, draw, (ordered - missing, Decimal(0)))


def credit_note_expected(draw: Draw) -> Scenario:
    """An invoice for the whole order when part of its first line went back."""
    scenario = countable(draw)
    ordered = scenario.invoice.lines[0].quantity
    returned = Decimal(draw.rng.randint(1, int(ordered) - 1))
    return received(scenario, draw, (ordered - returned, returned))


APPROVE = (
    *5 * (Case("clean", "approve", RULES["match"], clean),),
    Case("clean_over_10000", "approve", RULES["match"], over_10000),
    *3 * (Case("discount_taken", "approve", RULES["discount"], discount_taken),),
    *3 * (Case("paid_late", "approve", RULES["late"], paid_late),),
)
REJECT = (
    *2 * (Case("price_over_tolerance", "reject", RULES["price"], price_over),),
    Case("billed_over_ordered", "reject", RULES["quantity_ordered"], billed_over_ordered),
    Case("penalty_rate_missing", "reject", RULES["details_commerce"], penalty_rate_missing),
    Case("vat_number_missing", "reject", RULES["details_vat"], vat_number_missing),
    Case("duplicate", "reject", RULES["duplicate"], duplicate),
    Case("totals_wrong", "reject", RULES["totals"], totals_wrong),
)
HOLD = (
    *2 * (Case("no_receipt", "hold", RULES["receipt"], missing_receipt, "missing_receipt"),),
    *2 * (Case("part_received", "hold", RULES["receipt"], partial_delivery, "partial_delivery"),),
    *2
    * (
        Case(
            "part_returned",
            "hold",
            RULES["returns"],
            credit_note_expected,
            "credit_note_expected",
        ),
    ),
)
CASES = APPROVE + REJECT + HOLD
