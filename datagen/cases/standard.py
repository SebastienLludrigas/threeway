"""The standard set: clean invoices and ordinary discrepancies."""

from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal

from datagen import amounts
from datagen.cases.base import (
    TRIES,
    Case,
    Draw,
    Scenario,
    clean,
    line_of,
    paid_before,
    receipt,
    some_lines,
    with_invoice,
    with_line,
)
from datagen.company import REFERENCE_DATE
from datagen.models import Discount, ReceiptLine
from datagen.policy import RULES, SIGN_OFF_THRESHOLD, VAT_NUMBER_NEEDED_OVER
from datagen.suppliers import ITEMS, Item
from datagen.working_days import working_day

DISCOUNT_DAYS = 10
DISCOUNT_RATES = ("1", "1.5", "2", "3")


def largest(item: Item) -> range:
    """The top quarter of the quantities one order usually asks for."""
    return item.quantities[-max(1, len(item.quantities) // 4) :]


def over_10000(draw: Draw) -> Scenario:
    """A clean invoice of more than €10,000: every item of a supplier whose large orders
    reach that much, each in one of its largest usual quantities."""
    suppliers = [
        supplier
        for supplier in draw.suppliers
        if amounts.total(line_of(item, largest(item)[0]) for item in ITEMS[supplier.id])
        > SIGN_OFF_THRESHOLD
    ]
    supplier = draw.rng.choice(suppliers)
    lines = tuple(line_of(item, draw.rng.choice(largest(item))) for item in ITEMS[supplier.id])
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
    """An invoice past its due date, by two months at most."""
    return due(draw, draw.rng.randint(2, 60))


def price_below_order(draw: Draw) -> Scenario:
    """One line billed below the order's price: accepted at the invoice's own price."""
    scenario = clean(draw)
    rank = draw.rng.randrange(len(scenario.invoice.lines))
    ordered = scenario.invoice.lines[rank].unit_price
    price = amounts.to_cents(ordered * (100 - draw.rng.randint(2, 12)) / 100)
    return with_line(scenario, rank, unit_price=min(price, ordered - amounts.CENT))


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


def line_not_ordered(draw: Draw) -> Scenario:
    """An invoice whose last line isn't on the order."""
    supplier = draw.rng.choice(draw.suppliers)
    count = draw.rng.randint(2, len(ITEMS[supplier.id]))
    lines = some_lines(draw.rng, supplier, count=count)
    return with_invoice(clean(draw, supplier=supplier, lines=lines[:-1]), lines=lines)


def order_unknown(draw: Draw) -> Scenario:
    """An invoice that cites an order number nobody recorded."""
    return replace(clean(draw), orders=(), receipts=())


def no_order(draw: Draw) -> Scenario:
    """An invoice that cites no purchase order, and none was placed."""
    return replace(with_invoice(clean(draw), order_number=None), orders=(), receipts=())


def vat_10_percent(draw: Draw) -> Scenario:
    """Every item of the caterer: meals at 10% VAT, delivery and hire at 20%."""
    supplier = next(s for s in draw.suppliers if s.name == "Restauration Colin Traiteur")
    lines = some_lines(draw.rng, supplier, count=len(ITEMS[supplier.id]))
    return clean(draw, supplier=supplier, lines=lines)


def penalty_rate_missing(draw: Draw) -> Scenario:
    """An invoice that states neither its penalty rate nor the recovery fee."""
    return with_invoice(clean(draw), penalty_rate=None)


def vat_number_missing(draw: Draw) -> Scenario:
    """An invoice of more than €150 before VAT that doesn't state the seller's VAT number."""
    for _ in range(TRIES):
        supplier = draw.rng.choice(draw.suppliers)
        lines = some_lines(draw.rng, supplier)
        if amounts.net(lines) > VAT_NUMBER_NEEDED_OVER:
            scenario = clean(draw, supplier=supplier, lines=lines)
            return with_invoice(scenario, seller=replace(supplier, vat_number=None))
    raise RuntimeError("No order of more than €150 was drawn.")


def duplicate(draw: Draw) -> Scenario:
    """An invoice already paid, sent again as it was."""
    return paid_before(draw)


def with_wrong_vat(scenario: Scenario, draw: Draw) -> Scenario:
    """The scenario with a VAT that is more than its lines give, and a total that follows it."""
    extra = Decimal(draw.rng.choice(("0.90", "10.00", "27.00", "100.00")))
    return with_invoice(scenario, vat_error=extra)


def totals_wrong(draw: Draw) -> Scenario:
    """An invoice whose VAT is more than its lines give, and whose total follows that VAT."""
    return with_wrong_vat(clean(draw), draw)


def missing_receipt(draw: Draw) -> Scenario:
    """An invoice for an order with no receipt recorded."""
    return replace(clean(draw), receipts=())


def countable(draw: Draw, issued: date | None = None) -> Scenario:
    """A clean scenario whose first line counts at least four units."""
    supplier, item = draw.rng.choice(
        [
            (supplier, item)
            for supplier in draw.suppliers
            for item in ITEMS[supplier.id]
            if item.quantities[-1] >= 4 and not item.extra
        ]
    )
    first = line_of(item, draw.rng.choice([q for q in item.quantities if q >= 4]))
    others = [x for x in some_lines(draw.rng, supplier) if x.description != item.description]
    return clean(draw, supplier=supplier, lines=(first, *others), issued=issued)


def received(scenario: Scenario, draw: Draw, *deliveries: tuple[Decimal, Decimal]) -> Scenario:
    """The scenario with one receipt for each delivery of its first line.

    A delivery is what was accepted and what was returned. The other lines come in full,
    with the first delivery. Each delivery is on the working day before the one that follows.
    """
    order, (first, *others) = scenario.orders[0], scenario.invoice.lines
    on = scenario.receipts[0].date
    receipts = []
    for rank, (accepted, returned) in enumerate(deliveries):
        lines = [ReceiptLine(first.description, accepted, returned)]
        if rank == 0:
            lines += [ReceiptLine(x.description, x.quantity, Decimal(0)) for x in others]
        receipts.append(receipt(draw, order, on, tuple(lines)))
        on = working_day(on - timedelta(days=1))
    return replace(scenario, receipts=tuple(reversed(receipts)))


def partial_delivery(draw: Draw) -> Scenario:
    """An invoice for the whole order when part of its first line is still to come."""
    scenario = countable(draw)
    ordered = scenario.invoice.lines[0].quantity
    missing = Decimal(draw.rng.randint(1, int(ordered) - 1))
    return received(scenario, draw, (ordered - missing, Decimal(0)))


def part_billed_as_received(draw: Draw) -> Scenario:
    """An order received in part, and billed for that part only."""
    scenario = partial_delivery(draw)
    return with_line(scenario, 0, quantity=scenario.receipts[0].lines[0].accepted)


def two_receipts(draw: Draw) -> Scenario:
    """An order received in two deliveries that add up to what is billed."""
    scenario = countable(draw)
    ordered = scenario.invoice.lines[0].quantity
    first = Decimal(draw.rng.randint(1, int(ordered) - 1))
    return received(scenario, draw, (first, Decimal(0)), (ordered - first, Decimal(0)))


def credit_note_expected(draw: Draw) -> Scenario:
    """An invoice for the whole order when part of its first line went back."""
    scenario = countable(draw)
    ordered = scenario.invoice.lines[0].quantity
    returned = Decimal(draw.rng.randint(1, int(ordered) - 1))
    return received(scenario, draw, (ordered - returned, returned))


APPROVE = (
    *2 * (Case("clean", "approve", RULES["match"], clean),),
    Case("clean_over_10000", "approve", RULES["match"], over_10000),
    *2 * (Case("discount_taken", "approve", RULES["discount"], discount_taken),),
    *2 * (Case("paid_late", "approve", RULES["late"], paid_late),),
    Case("part_billed_as_received", "approve", RULES["quantity_ordered"], part_billed_as_received),
    Case("price_below_order", "approve", RULES["price"], price_below_order),
    Case("vat_10_percent", "approve", RULES["vat_rate"], vat_10_percent),
    Case("two_receipts", "approve", RULES["receipt"], two_receipts),
)
REJECT = (
    Case("price_over_tolerance", "reject", RULES["price"], price_over),
    Case("billed_over_ordered", "reject", RULES["quantity_ordered"], billed_over_ordered),
    Case("penalty_rate_missing", "reject", RULES["details_commerce"], penalty_rate_missing),
    Case("vat_number_missing", "reject", RULES["details_vat"], vat_number_missing),
    Case("duplicate", "reject", RULES["duplicate"], duplicate),
    Case("totals_wrong", "reject", RULES["totals"], totals_wrong),
    Case("line_not_ordered", "reject", RULES["lines"], line_not_ordered),
    Case("order_unknown", "reject", RULES["order_of_supplier"], order_unknown),
    Case("no_order", "reject", RULES["order_needed"], no_order),
)
HOLD = (
    Case("no_receipt", "hold", RULES["receipt"], missing_receipt, "missing_receipt"),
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
