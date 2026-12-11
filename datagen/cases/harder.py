"""The harder set: cases that need careful reading or calculation."""

from collections import Counter
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

from datagen import amounts
from datagen.cases.base import (
    TRIES,
    Case,
    Draw,
    Scenario,
    already_paid,
    clean,
    line_of,
    paid_before,
    some_lines,
    with_invoice,
    with_line,
)
from datagen.cases.standard import (
    DISCOUNT_DAYS,
    countable,
    due,
    partial_delivery,
    price_over,
    received,
    with_discount,
    with_wrong_vat,
)
from datagen.company import REFERENCE_DATE
from datagen.models import Discount, Line, Supplier
from datagen.policy import OVERRUN_CAP, PRICE_TOLERANCE, RULES
from datagen.suppliers import ITEMS, Item

CENT = Decimal("0.01")
AT_TOLERANCE = 1 + PRICE_TOLERANCE / 100


def named(draw: Draw, name: str) -> Supplier:
    return next(s for s in draw.suppliers if s.name == name)


def lines_of(supplier: Supplier, *wanted: tuple[str, str, str]) -> tuple[Line, ...]:
    """Lines of the supplier's items, each given as description, quantity and price."""
    rates = {item.description: item.vat_rate for item in ITEMS[supplier.id]}
    return tuple(Line(d, Decimal(q), Decimal(p), rates[d]) for d, q, p in wanted)


def under_cap(item: Item) -> list[int]:
    """The usual quantities of an item that the overrun cap allows at a cent over the tolerance."""
    most = int(OVERRUN_CAP / (item.unit_price * PRICE_TOLERANCE / 100 + CENT))
    return [quantity for quantity in item.quantities if quantity <= most]


def priced_by_half_euros(draw: Draw) -> Scenario:
    """A clean one-line scenario whose price the tolerance moves by whole cents.

    It counts no more units than the overrun cap allows at a cent over the tolerance, so the
    cases built on it are decided by the percentage alone.
    """
    choices = [
        (supplier, item)
        for supplier in draw.suppliers
        for item in ITEMS[supplier.id]
        if item.unit_price >= 10
        and item.unit_price % Decimal("0.50") == 0
        and under_cap(item)
        and not item.extra
    ]
    supplier, item = draw.rng.choice(choices)
    line = line_of(item, draw.rng.choice(under_cap(item)))
    return clean(draw, supplier=supplier, lines=(line,))


def price_within_tolerance(draw: Draw) -> Scenario:
    """A price above the order's, by less than the tolerance."""
    scenario = priced_by_half_euros(draw)
    rise = Decimal(draw.rng.choice(("0.5", "1", "1.5")))
    price = scenario.invoice.lines[0].unit_price * (100 + rise) / 100
    return with_line(scenario, 0, unit_price=amounts.to_cents(price))


def price_at_tolerance(draw: Draw) -> Scenario:
    """A price above the order's by exactly the tolerance."""
    scenario = priced_by_half_euros(draw)
    price = scenario.invoice.lines[0].unit_price * AT_TOLERANCE
    return with_line(scenario, 0, unit_price=amounts.to_cents(price))


def price_just_over_tolerance(draw: Draw) -> Scenario:
    """A price one cent over what the tolerance allows."""
    scenario = priced_by_half_euros(draw)
    price = scenario.invoice.lines[0].unit_price * AT_TOLERANCE + CENT
    return with_line(scenario, 0, unit_price=amounts.to_cents(price))


def around_overrun_cap(draw: Draw, extra: Decimal) -> Scenario:
    """One line billed above its order, inside the tolerance, for an overrun of the cap.

    `extra` is added to the unit price that puts the invoice exactly at the cap.
    """
    supplier = named(draw, "Soudure Henry Fournitures")
    lines = lines_of(
        supplier,
        ("Gaz argon, bouteille B50", "40", "88.00"),
        ("Fil de soudage MIG 1 mm, bobine 15 kg", "12", "46.00"),
    )
    scenario = clean(draw, supplier=supplier, lines=lines)
    price = lines[0].unit_price + OVERRUN_CAP / lines[0].quantity + extra
    return with_line(scenario, 0, unit_price=price)


def overrun_at_cap(draw: Draw) -> Scenario:
    """A price inside the tolerance, for an overrun of exactly the cap."""
    return around_overrun_cap(draw, Decimal(0))


def overrun_over_cap(draw: Draw) -> Scenario:
    """A price inside the tolerance, one cent a unit over what the cap allows."""
    return around_overrun_cap(draw, CENT)


def billed_at(draw: Draw, supplier: Supplier, lines: tuple[Line, ...], *prices: str) -> Scenario:
    """A clean scenario for the lines ordered, each billed at the price given for it."""
    scenario = clean(draw, supplier=supplier, lines=lines)
    for rank, price in enumerate(prices):
        scenario = with_line(scenario, rank, unit_price=Decimal(price))
    return scenario


def overrun_over_cap_across_lines(draw: Draw) -> Scenario:
    """Every line billed above its order, each inside the tolerance and under the cap.

    The overruns are €32.00, €24.00 and €12.00: together they are over the cap.
    """
    supplier = named(draw, "Peintures Guérin SAS")
    lines = lines_of(
        supplier,
        ("Peinture époxy grise, pot 20 kg", "16", "148.00"),
        ("Apprêt antirouille, pot 5 kg", "30", "54.00"),
        ("Diluant, bidon 5 L", "40", "22.40"),
    )
    return billed_at(draw, supplier, lines, "150.00", "54.80", "22.70")


def overrun_not_offset_by_lower_price(draw: Draw) -> Scenario:
    """Two lines billed above their order and one well below it.

    The overruns are €29.00 and €30.00, each inside the tolerance: together they are over the
    cap. The third line is €80.00 under its order, so the invoice comes to less than the
    order, and still the overrun counts only the lines billed above.
    """
    supplier = named(draw, "Bureautique Huet Mobilier")
    lines = lines_of(
        supplier,
        ("Bureau droit 160 cm", "10", "289.00"),
        ("Fauteuil de bureau ergonomique", "12", "214.00"),
        ("Armoire haute à rideaux", "4", "365.00"),
    )
    return billed_at(draw, supplier, lines, "291.90", "216.50", "345.00")


def discount_last_day(draw: Draw) -> Scenario:
    """A discount whose window closes on the reference date."""
    issued = REFERENCE_DATE - timedelta(days=DISCOUNT_DAYS)
    return with_discount(clean(draw, issued=issued), draw)


def discount_day_after(draw: Draw) -> Scenario:
    """A discount whose window closed the day before the reference date."""
    issued = REFERENCE_DATE - timedelta(days=DISCOUNT_DAYS + 1)
    return with_discount(clean(draw, issued=issued), draw)


def due_today(draw: Draw) -> Scenario:
    """An invoice due on the reference date: not late."""
    return due(draw, 0)


def one_day_late(draw: Draw) -> Scenario:
    """An invoice due the day before the reference date."""
    return due(draw, 1)


def rounds_apart(supplier: Supplier) -> bool:
    """Whether a supplier sells at two VAT rates, with a VAT that can round apart.

    Rounding line by line differs from rounding by rate only when two items share a rate
    and the VAT on one unit of each isn't a whole number of cents.
    """
    items = ITEMS[supplier.id]
    odd = Counter(item.vat_rate for item in items if item.unit_price * item.vat_rate % 1)
    return len({item.vat_rate for item in items}) > 1 and max(odd.values(), default=0) > 1


def several_vat_rates(draw: Draw) -> Scenario:
    """Every item of a supplier that sells at two VAT rates.

    The quantities are drawn until rounding the VAT line by line would give another total.
    """
    supplier = draw.rng.choice([s for s in draw.suppliers if rounds_apart(s)])
    for _ in range(TRIES):
        lines = some_lines(draw.rng, supplier, count=len(ITEMS[supplier.id]))
        by_line = sum(amounts.to_cents(amounts.net([x]) * x.vat_rate / 100) for x in lines)
        if by_line != amounts.total(lines) - amounts.net(lines):
            return clean(draw, supplier=supplier, lines=lines)
    raise RuntimeError(f"No quantities of {supplier.name} round the VAT apart.")


def vat_half_cent(draw: Draw) -> Scenario:
    """A VAT that falls on half a cent: €183.00 at 5.5% is €10.065, stated as €10.07.

    Rounding half to even would give €10.06, and call the invoice's totals wrong.
    """
    supplier = named(draw, "Café Bonnet Distribution")
    lines = lines_of(
        supplier,
        ("Café grains arabica 1 kg", "10", "14.90"),
        ("Thé noir, boîte de 100 sachets", "5", "6.80"),
        ("Gobelets carton 20 cl, lot de 1000", "2", "38.00"),
    )
    return clean(draw, supplier=supplier, lines=lines)


def around_150(draw: Draw, last_price: str) -> Scenario:
    """An invoice of €150.00 before VAT, give or take a cent, without the seller's VAT number."""
    supplier = named(draw, "Café Bonnet Distribution")
    lines = lines_of(
        supplier,
        ("Café grains arabica 1 kg", "5", "14.90"),
        ("Sucre bûchettes, carton de 500", "5", "7.50"),
        ("Gobelets carton 20 cl, lot de 1000", "1", last_price),
    )
    scenario = clean(draw, supplier=supplier, lines=lines)
    return with_invoice(scenario, seller=replace(supplier, vat_number=None))


def vat_number_missing_at_150(draw: Draw) -> Scenario:
    """Exactly €150.00 before VAT: the law lets it leave out the seller's VAT number."""
    return around_150(draw, "38.00")


def vat_number_missing_just_over_150(draw: Draw) -> Scenario:
    """€150.01 before VAT: the seller's VAT number is missing."""
    return around_150(draw, "38.01")


def no_receipt_price_over(draw: Draw) -> Scenario:
    """A price well over the order's, on an order with no receipt: the reject wins."""
    return replace(price_over(draw), receipts=())


def part_received_totals_wrong(draw: Draw) -> Scenario:
    """Totals that don't add up, on an order received in part: the reject wins."""
    return with_wrong_vat(partial_delivery(draw), draw)


def two_receipts_short(draw: Draw) -> Scenario:
    """An order received in two deliveries, still short of what is billed."""
    scenario = countable(draw)
    ordered = int(scenario.invoice.lines[0].quantity)
    first = draw.rng.randint(1, ordered - 2)
    second = draw.rng.randint(1, ordered - 1 - first)
    return received(scenario, draw, (Decimal(first), Decimal(0)), (Decimal(second), Decimal(0)))


def around_10000(draw: Draw, last_price: str) -> Scenario:
    """A clean invoice whose total sits at the sign-off threshold, give or take a cent."""
    supplier = named(draw, "Logiciels Mercier SAS")
    lines = lines_of(
        supplier,
        ("Licence GPAO, poste annuel", "10", "480.00"),
        ("Paramétrage (heure)", "20", "95.00"),
        ("Maintenance annuelle GPAO", "1", last_price),
    )
    return clean(draw, supplier=supplier, lines=lines)


def exactly_10000(draw: Draw) -> Scenario:
    """A total of exactly €10,000.00."""
    return around_10000(draw, "1633.33")


def just_over_10000(draw: Draw) -> Scenario:
    """A total of €10,000.01."""
    return around_10000(draw, "1633.34")


def with_open_discount(
    draw: Draw, supplier: Supplier, lines: tuple[Line, ...], rate: str
) -> Scenario:
    """A clean scenario for the lines given, inside the window of a discount at `rate` percent."""
    issued = REFERENCE_DATE - timedelta(days=draw.rng.randint(2, DISCOUNT_DAYS - 1))
    scenario = clean(draw, supplier=supplier, lines=lines, issued=issued)
    deadline = issued + timedelta(days=DISCOUNT_DAYS)
    return with_invoice(scenario, discount=Discount(Decimal(rate), deadline))


def discount_brings_under_10000(draw: Draw) -> Scenario:
    """A total of €10,200.00 that a 2% discount brings down to €9,996.00."""
    supplier = named(draw, "Aciers du Rhône SA")
    lines = lines_of(
        supplier,
        ("Tôle acier S235 2 mm, 1000 × 2000", "100", "48.50"),
        ("Cornière 50 × 50 × 5, 6 m", "50", "36.20"),
        ("Fer plat 40 × 5, 6 m", "100", "18.40"),
    )
    return with_open_discount(draw, supplier, lines, "2")


def discount_half_cent(draw: Draw) -> Scenario:
    """A discount that lands on half a cent: €1,601.25 less 2% is €1,569.225, paid €1,569.23.

    Rounding half to even would pay €1,569.22.
    """
    supplier = named(draw, "Restauration Colin Traiteur")
    lines = lines_of(
        supplier,
        ("Plateau-repas", "35", "16.50"),
        ("Buffet froid par personne", "35", "24.00"),
        ("Livraison", "1", "35.00"),
    )
    return with_open_discount(draw, supplier, lines, "2")


def wrong_vat_rate(draw: Draw) -> Scenario:
    """A line the order has at a reduced VAT rate, billed at 20%."""
    supplier = named(draw, "Café Bonnet Distribution")
    lines = some_lines(draw.rng, supplier, count=len(ITEMS[supplier.id]))
    scenario = clean(draw, supplier=supplier, lines=lines)
    rank = next(rank for rank, line in enumerate(lines) if line.vat_rate != 20)
    return with_line(scenario, rank, vat_rate=Decimal(20))


def duplicate_number_respelled(draw: Draw) -> Scenario:
    """An invoice already paid, sent again with its number written another way."""
    scenario = paid_before(draw)
    number = scenario.invoice.number
    respelled = draw.rng.choice(
        (number.replace("-", " "), number.replace("-", ""), number.lower().replace("-", "/"))
    )
    return with_invoice(scenario, number=respelled)


def order_of_another_supplier(draw: Draw) -> Scenario:
    """An invoice that cites an order placed with another supplier, received and paid."""
    supplier, other = draw.rng.sample(draw.suppliers, 2)
    scenario = clean(draw, supplier=supplier)
    cited = paid_before(draw, other)
    return replace(
        with_invoice(scenario, order_number=cited.orders[0].number),
        orders=cited.orders,
        receipts=cited.receipts,
        paid=cited.paid,
    )


def returned_line(draw: Draw) -> Scenario:
    """Two lines or more, the first one refused at the dock and sent back whole."""
    supplier = draw.rng.choice(draw.suppliers)
    count = draw.rng.randint(2, len(ITEMS[supplier.id]))
    scenario = clean(draw, supplier=supplier, lines=some_lines(draw.rng, supplier, count=count))
    return received(scenario, draw, (Decimal(0), scenario.invoice.lines[0].quantity))


def receipt_on_another_order(draw: Draw) -> Scenario:
    """An order with no receipt, from a supplier whose earlier order was received and paid."""
    supplier = draw.rng.choice(draw.suppliers)
    scenario = clean(draw, supplier=supplier)
    earlier = scenario.invoice.issue_date - timedelta(days=draw.rng.randint(20, 40))
    before = already_paid(clean(draw, supplier=supplier, issued=earlier), draw)
    return replace(
        scenario,
        orders=(*scenario.orders, *before.orders),
        receipts=before.receipts,
        paid=before.paid,
    )


APPROVE = (
    Case("price_within_tolerance", "approve", RULES["price"], price_within_tolerance),
    Case("price_at_tolerance", "approve", RULES["price"], price_at_tolerance),
    Case("discount_last_day", "approve", RULES["discount"], discount_last_day),
    Case("discount_day_after", "approve", RULES["discount"], discount_day_after),
    Case("due_today", "approve", RULES["match"], due_today),
    Case("one_day_late", "approve", RULES["late"], one_day_late),
    Case("several_vat_rates", "approve", RULES["totals"], several_vat_rates),
    Case("vat_half_cent", "approve", RULES["totals"], vat_half_cent),
    Case("overrun_at_cap", "approve", RULES["price"], overrun_at_cap),
    Case("exactly_10000", "approve", RULES["match"], exactly_10000),
    Case("just_over_10000", "approve", RULES["match"], just_over_10000),
    Case("discount_brings_under_10000", "approve", RULES["discount"], discount_brings_under_10000),
    Case("discount_half_cent", "approve", RULES["rounding"], discount_half_cent),
    Case("vat_number_missing_at_150", "approve", RULES["details_vat"], vat_number_missing_at_150),
)
REJECT = (
    Case("overrun_over_cap", "reject", RULES["price"], overrun_over_cap),
    Case("price_just_over_tolerance", "reject", RULES["price"], price_just_over_tolerance),
    Case("wrong_vat_rate", "reject", RULES["vat_rate"], wrong_vat_rate),
    Case(
        "overrun_over_cap_across_lines",
        "reject",
        RULES["price"],
        overrun_over_cap_across_lines,
    ),
    Case(
        "overrun_not_offset_by_lower_price",
        "reject",
        RULES["price"],
        overrun_not_offset_by_lower_price,
    ),
    Case(
        "vat_number_missing_just_over_150",
        "reject",
        RULES["details_vat"],
        vat_number_missing_just_over_150,
    ),
    Case("no_receipt_price_over", "reject", RULES["reject_wins"], no_receipt_price_over),
    Case("part_received_totals_wrong", "reject", RULES["reject_wins"], part_received_totals_wrong),
)
HOLD = (
    Case("two_receipts_short", "hold", RULES["receipt"], two_receipts_short, "partial_delivery"),
    Case("returned_line", "hold", RULES["returns"], returned_line, "credit_note_expected"),
    Case(
        "receipt_on_another_order",
        "hold",
        RULES["receipt"],
        receipt_on_another_order,
        "missing_receipt",
    ),
)
CASES = APPROVE + REJECT + HOLD
