"""The amount to pay: totals, VAT by rate, discount, penalties and the one rounding."""

from datetime import date
from decimal import Decimal

from datagen import amounts
from datagen.models import Discount, Line

DUE = date(2026, 12, 2)


def line(quantity: str, unit_price: str, vat_rate: str = "20") -> Line:
    return Line("Article", Decimal(quantity), Decimal(unit_price), Decimal(vat_rate))


def test_vat_is_rounded_for_each_rate_and_not_for_each_line():
    # Each line carries 0.004 of VAT: by line it rounds to 0.00, by rate to 0.01.
    lines = (line("1", "0.02"), line("1", "0.02"), line("1", "0.02"))
    assert amounts.vat_by_rate(lines) == {Decimal(20): (Decimal("0.06"), Decimal("0.01"))}
    assert amounts.total(lines) == Decimal("0.07")


def test_each_vat_rate_has_its_own_base_and_vat():
    lines = (line("2", "10.00", "20"), line("3", "1.15", "5.5"))
    assert amounts.vat_by_rate(lines) == {
        Decimal(20): (Decimal("20.00"), Decimal("4.00")),
        Decimal("5.5"): (Decimal("3.45"), Decimal("0.19")),
    }
    assert amounts.net(lines) == Decimal("23.45")
    assert amounts.total(lines) == Decimal("27.64")


def test_discount_applies_on_the_last_day_of_its_window():
    discount = Discount(Decimal(2), deadline=date(2026, 12, 2))
    paid = amounts.amount_due(Decimal("13108.20"), date(2026, 12, 30), discount, None, DUE)
    assert paid == Decimal("12846.04")


def test_discount_is_lost_the_day_after_its_window():
    discount = Discount(Decimal(2), deadline=date(2026, 12, 1))
    paid = amounts.amount_due(Decimal("13108.20"), date(2026, 12, 30), discount, None, DUE)
    assert paid == Decimal("13108.20")


def test_no_penalty_when_paid_on_the_due_date():
    paid = amounts.amount_due(Decimal("1200.00"), date(2026, 12, 2), None, Decimal("12.15"), DUE)
    assert paid == Decimal("1200.00")


def test_one_day_late_adds_one_day_of_interest_and_the_fee():
    # 1200.00 x 12.15% / 365 = 0.39945..., plus 40.00
    paid = amounts.amount_due(Decimal("1200.00"), date(2026, 12, 1), None, Decimal("12.15"), DUE)
    assert paid == Decimal("1240.40")


def test_late_payment_matches_the_mockup():
    # 29 days at 12.15% on 4120.80 is 39.78, plus 40.00
    paid = amounts.amount_due(Decimal("4120.80"), date(2026, 11, 3), None, Decimal("12.15"), DUE)
    assert paid == Decimal("4200.58")


def test_amount_is_rounded_once_half_up():
    # 150.25 less 2% is exactly 147.245: half up gives 147.25, half even 147.24.
    discount = Discount(Decimal(2), deadline=DUE)
    assert amounts.amount_due(Decimal("150.25"), DUE, discount, None, DUE) == Decimal("147.25")


def test_amounts_stay_decimal():
    paid = amounts.amount_due(Decimal("1200.00"), date(2026, 12, 1), None, Decimal("12.15"), DUE)
    assert isinstance(paid, Decimal)
    assert isinstance(amounts.total((line("1", "0.02"),)), Decimal)
