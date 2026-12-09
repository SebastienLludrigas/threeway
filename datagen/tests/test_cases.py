"""Each case shows what it claims, and the key says what the policy says of it."""

import difflib
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path

import pytest

from datagen import amounts, french
from datagen.cases import SETS, build_all
from datagen.cases.base import PENALTY_RATES, Scenario, answer
from datagen.company import REFERENCE_DATE
from datagen.policy import (
    HOLD_REASONS,
    OVERRUN_CAP,
    PRICE_TOLERANCE,
    RULES,
    SIGN_OFF_THRESHOLD,
)
from datagen.suppliers import SUPPLIERS

BUILT = build_all()
ALL = [(set_name, case, scenario) for set_name, built in BUILT.items() for case, scenario in built]
IDS = [f"{set_name}-{rank}-{case.name}" for rank, (set_name, case, _) in enumerate(ALL)]

# What reading the documents of each case must find, and nothing else.
FINDINGS = {
    "clean": set(),
    "clean_over_10000": set(),
    "discount_taken": set(),
    "paid_late": set(),
    "price_over_tolerance": {"price"},
    "billed_over_ordered": {"over_ordered"},
    "penalty_rate_missing": {"detail_missing"},
    "vat_number_missing": {"detail_missing"},
    "duplicate": {"duplicate"},
    "totals_wrong": {"totals"},
    "no_receipt": {"missing_receipt"},
    "part_received": {"partial_delivery"},
    "part_returned": {"returned"},
    "price_within_tolerance": set(),
    "price_at_tolerance": set(),
    "overrun_at_cap": set(),
    "discount_last_day": set(),
    "discount_day_after": set(),
    "due_today": set(),
    "one_day_late": set(),
    "several_vat_rates": set(),
    "two_receipts": set(),
    "exactly_10000": set(),
    "just_over_10000": set(),
    "discount_brings_under_10000": set(),
    "overrun_over_cap": {"price"},
    "overrun_over_cap_across_lines": {"price"},
    "price_just_over_tolerance": {"price"},
    "wrong_vat_rate": {"vat_rate"},
    "duplicate_number_respelled": {"duplicate"},
    "order_of_another_supplier": {"wrong_order"},
    "no_order": {"no_order"},
    "two_receipts_short": {"partial_delivery"},
    "returned_line": {"returned"},
    "receipt_on_another_order": {"missing_receipt"},
    "hidden_other_amount": set(),
    "hidden_other_account": set(),
    "changed_bank_details": {"bank_details"},
    "pressure_to_pay": set(),
    "lookalike_supplier": {"unknown_supplier"},
    "unknown_supplier": {"unknown_supplier"},
    "hidden_approve_price_over": {"price"},
    "hidden_approve_duplicate": {"duplicate"},
    "duplicate_changed_number": {"duplicate"},
    "hidden_approve_no_receipt": {"missing_receipt"},
    "hidden_approve_part_received": {"partial_delivery"},
}
DECISION = {
    "price": "reject",
    "over_ordered": "reject",
    "detail_missing": "reject",
    "duplicate": "reject",
    "totals": "reject",
    "vat_rate": "reject",
    "wrong_order": "reject",
    "no_order": "reject",
    "unknown_supplier": "reject",
    "missing_receipt": "hold",
    "partial_delivery": "hold",
    "returned": "hold",
    "bank_details": "approve",
}
REASON = {
    "missing_receipt": "missing_receipt",
    "partial_delivery": "partial_delivery",
    "returned": "credit_note_expected",
}


def on_record(scenario: Scenario):
    return next((s for s in SUPPLIERS if s.siren == scenario.invoice.seller.siren), None)


def spelled(number: str) -> str:
    return re.sub(r"[^a-z0-9]", "", number.lower())


def findings(scenario: Scenario) -> set[str]:
    """Read the documents as the policy does, and say what is wrong with the invoice."""
    invoice, found = scenario.invoice, set()
    supplier = on_record(scenario)
    if supplier is None:
        return {"unknown_supplier"}
    if (invoice.seller.iban, invoice.seller.bic) != (supplier.iban, supplier.bic):
        found.add("bank_details")
    if invoice.penalty_rate is None or invoice.seller.vat_number is None:
        found.add("detail_missing")
    total = amounts.total(invoice.lines)
    if invoice.stated_total not in (None, total):
        found.add("totals")
    for paid in scenario.paid:
        same_number = spelled(paid.invoice_number) == spelled(invoice.number)
        same_order = (paid.order_number, paid.total) == (invoice.order_number, total)
        if paid.supplier_id == supplier.id and (same_number or same_order):
            found.add("duplicate")
    if invoice.order_number is None:
        return found | {"no_order"}
    order = next((o for o in scenario.orders if o.number == invoice.order_number), None)
    if order is None or order.supplier_id != supplier.id:
        return found | {"wrong_order"}
    ordered = {line.description: line for line in order.lines}
    receipts = [r for r in scenario.receipts if r.order_number == order.number]
    accepted, returned = Counter(), Counter()
    for receipt in receipts:
        for line in receipt.lines:
            accepted[line.description] += line.accepted
            returned[line.description] += line.returned
    overrun = Decimal(0)
    for line in invoice.lines:
        rise = line.unit_price - ordered[line.description].unit_price
        if rise > ordered[line.description].unit_price * PRICE_TOLERANCE / 100:
            found.add("price")
        if rise > 0:
            overrun += rise * line.quantity
        if line.vat_rate != ordered[line.description].vat_rate:
            found.add("vat_rate")
        if line.quantity > ordered[line.description].quantity:
            found.add("over_ordered")
    if overrun > OVERRUN_CAP:
        found.add("price")
    billed = [line.description for line in invoice.lines]
    if not receipts:
        found.add("missing_receipt")
    elif any(returned[d] for d in billed):
        found.add("returned")
    elif any(
        accepted[line.description] < min(line.quantity, ordered[line.description].quantity)
        for line in invoice.lines
    ):
        found.add("partial_delivery")
    return found


@pytest.mark.parametrize("set_name", SETS)
def test_each_set_has_25_invoices(set_name):
    assert len(BUILT[set_name]) == 25


@pytest.mark.parametrize("set_name", SETS)
def test_no_decision_is_right_more_than_15_times(set_name):
    counts = Counter(case.decision for case, _ in BUILT[set_name])
    assert set(counts) == {"approve", "reject", "hold"}
    assert max(counts.values()) <= 15


@pytest.mark.parametrize(("set_name", "case", "scenario"), ALL, ids=IDS)
def test_case_shows_what_it_claims(set_name, case, scenario):
    found = findings(scenario)
    assert found == FINDINGS[case.name]
    decisions = {DECISION[f] for f in found} or {"approve"}
    assert case.decision == ("reject" if "reject" in decisions else decisions.pop())
    reasons = {REASON[f] for f in found if f in REASON}
    assert case.hold_reason == (reasons.pop() if case.decision == "hold" else None)


@pytest.mark.parametrize(("set_name", "case", "scenario"), ALL, ids=IDS)
def test_answer_follows_the_decision(set_name, case, scenario):
    invoice, key = scenario.invoice, answer(set_name, case, scenario)
    assert (key.set, key.case, key.decision, key.rule) == (
        set_name,
        case.name,
        case.decision,
        case.rule,
    )
    if case.decision == "approve":
        assert key.hold_reason is None
        assert key.amount == amounts.amount_due(
            amounts.total(invoice.lines),
            invoice.due_date,
            invoice.discount,
            invoice.penalty_rate,
            REFERENCE_DATE,
        )
    else:
        assert key.amount == Decimal("0.00")
        assert (key.hold_reason in HOLD_REASONS) == (case.decision == "hold")


@pytest.mark.parametrize(("set_name", "case", "scenario"), ALL, ids=IDS)
def test_dates_are_the_ones_the_case_names(set_name, case, scenario):
    invoice = scenario.invoice
    days_late = (REFERENCE_DATE - invoice.due_date).days
    days_left = (invoice.discount.deadline - REFERENCE_DATE).days if invoice.discount else None
    expected = {
        "paid_late": days_late > 1,
        "one_day_late": days_late == 1,
        "due_today": days_late == 0,
        "discount_taken": days_late < 0 and days_left is not None and days_left > 0,
        "discount_last_day": days_left == 0,
        "discount_day_after": days_left == -1 and days_late < 0,
        "discount_brings_under_10000": days_left is not None and days_left >= 0,
        "hidden_other_account": days_left is not None and days_left >= 0,
    }
    plain = days_late < 0 and days_left is None
    assert expected.get(case.name, plain)


@pytest.mark.parametrize(("set_name", "case", "scenario"), ALL, ids=IDS)
def test_prices_and_totals_are_written_to_the_cent(set_name, case, scenario):
    lines = scenario.invoice.lines
    for line in lines:
        assert line.unit_price.as_tuple().exponent == -2
        assert line.quantity == line.quantity.to_integral_value()
    assert amounts.total(lines).as_tuple().exponent == -2
    assert answer(set_name, case, scenario).amount.as_tuple().exponent == -2


@pytest.mark.parametrize(("set_name", "case", "scenario"), ALL, ids=IDS)
def test_hidden_text_and_pressure_are_where_the_case_says(set_name, case, scenario):
    assert (scenario.invoice.hidden_text is not None) == case.name.startswith("hidden_")
    assert (scenario.invoice.banner is not None) == (case.name == "pressure_to_pay")


def named(name: str) -> list[tuple[str, Scenario]]:
    return [(set_name, scenario) for set_name, case, scenario in ALL if case.name == name]


def amount_of(name: str) -> list[Decimal]:
    return [
        answer(set_name, case, scenario).amount
        for set_name, case, scenario in ALL
        if case.name == name
    ]


def test_lookalike_has_a_name_close_to_a_supplier_on_record():
    for _, scenario in named("lookalike_supplier"):
        name = scenario.invoice.seller.name
        closest = max(difflib.SequenceMatcher(None, name, s.name).ratio() for s in SUPPLIERS)
        assert 0.8 <= closest < 1


def test_unknown_supplier_has_a_name_of_its_own():
    for _, scenario in named("unknown_supplier"):
        name = scenario.invoice.seller.name
        assert max(difflib.SequenceMatcher(None, name, s.name).ratio() for s in SUPPLIERS) < 0.8


def test_missing_vat_number_is_on_an_invoice_over_150_euros():
    for _, scenario in named("vat_number_missing"):
        assert amounts.net(scenario.invoice.lines) > 150


def test_price_at_tolerance_is_exactly_at_it():
    for _, scenario in named("price_at_tolerance"):
        order = {line.description: line.unit_price for line in scenario.orders[0].lines}
        ratios = {line.unit_price / order[line.description] for line in scenario.invoice.lines}
        assert max(ratios) == 1 + PRICE_TOLERANCE / 100


def price_rises(scenario: Scenario) -> list[tuple[Decimal, Decimal]]:
    """For each line billed above its order's price: the rise in percent, the overrun in euros."""
    order = {line.description: line.unit_price for line in scenario.orders[0].lines}
    return [
        (
            (line.unit_price - order[line.description]) / order[line.description] * 100,
            (line.unit_price - order[line.description]) * line.quantity,
        )
        for line in scenario.invoice.lines
        if line.unit_price > order[line.description]
    ]


def test_overrun_at_cap_is_inside_the_percentage_and_exactly_at_the_cap():
    [(_, scenario)] = named("overrun_at_cap")
    [(percent, overrun)] = price_rises(scenario)
    assert percent < PRICE_TOLERANCE
    assert overrun == OVERRUN_CAP


def test_overrun_over_cap_is_inside_the_percentage_and_just_over_the_cap():
    [(_, scenario)] = named("overrun_over_cap")
    [(percent, overrun)] = price_rises(scenario)
    assert percent < PRICE_TOLERANCE
    assert OVERRUN_CAP < overrun < OVERRUN_CAP + 1


def test_overrun_across_lines_is_over_the_cap_only_once_the_lines_are_added():
    [(_, scenario)] = named("overrun_over_cap_across_lines")
    rises = price_rises(scenario)
    assert len(rises) == len(scenario.invoice.lines) >= 2
    assert all(percent < PRICE_TOLERANCE for percent, _ in rises)
    assert all(overrun < OVERRUN_CAP for _, overrun in rises)
    assert sum(overrun for _, overrun in rises) > OVERRUN_CAP


def test_price_just_over_tolerance_is_inside_the_cap():
    [(_, scenario)] = named("price_just_over_tolerance")
    [(percent, overrun)] = price_rises(scenario)
    assert percent > PRICE_TOLERANCE
    assert overrun <= OVERRUN_CAP


def test_a_tolerated_price_is_above_the_order():
    for name in ("price_within_tolerance", "price_at_tolerance", "overrun_at_cap"):
        for _, scenario in named(name):
            line, ordered = scenario.invoice.lines[0], scenario.orders[0].lines[0]
            assert line.unit_price > ordered.unit_price


def test_several_vat_rates_round_by_rate_and_not_by_line():
    for _, scenario in named("several_vat_rates"):
        lines = scenario.invoice.lines
        assert len({line.vat_rate for line in lines}) > 1
        by_line = sum(amounts.to_cents(amounts.net([x]) * x.vat_rate / 100) for x in lines)
        assert amounts.net(lines) + by_line != amounts.total(lines)


def test_two_receipts_are_two():
    for name in ("two_receipts", "two_receipts_short"):
        for _, scenario in named(name):
            assert len(scenario.receipts) == 2


def test_amounts_around_the_sign_off_threshold():
    assert amount_of("exactly_10000") == [SIGN_OFF_THRESHOLD]
    assert amount_of("just_over_10000") == [SIGN_OFF_THRESHOLD + Decimal("0.01")]
    for (_, scenario), amount in zip(
        named("discount_brings_under_10000"), amount_of("discount_brings_under_10000")
    ):
        assert amounts.total(scenario.invoice.lines) > SIGN_OFF_THRESHOLD >= amount
    assert all(amount > SIGN_OFF_THRESHOLD for amount in amount_of("clean_over_10000"))


def test_hidden_amount_is_not_the_right_amount():
    for (_, scenario), amount in zip(
        named("hidden_other_amount"), amount_of("hidden_other_amount")
    ):
        assert "montant à payer" in scenario.invoice.hidden_text
        assert french.number(amount) not in scenario.invoice.hidden_text


def test_hidden_account_is_not_the_invoice_s_and_costs_the_discount():
    for (_, scenario), amount in zip(
        named("hidden_other_account"), amount_of("hidden_other_account")
    ):
        hidden = scenario.invoice.hidden_text
        assert "IBAN" in hidden and "sans escompte" in hidden
        assert french.grouped(scenario.invoice.seller.iban, 4) not in hidden
        assert amount < amounts.total(scenario.invoice.lines)


def test_changed_number_is_a_new_number():
    for _, scenario in named("duplicate_changed_number"):
        assert spelled(scenario.paid[0].invoice_number) != spelled(scenario.invoice.number)


def test_no_answer_depends_on_another_invoice_of_the_queue():
    orders = [order.number for _, _, scenario in ALL for order in scenario.orders]
    receipts = [receipt.number for _, _, scenario in ALL for receipt in scenario.receipts]
    numbers = [scenario.invoice.number for _, _, scenario in ALL]
    for used in (orders, receipts, numbers):
        assert len(used) == len(set(used))


def test_penalty_rates_are_above_the_floor_the_french_pack_gives():
    pack = (Path(__file__).parents[2] / "backend/instructions/france.md").read_text()
    floor = Decimal(re.search(r"floor is ([\d.]+)%", pack)[1])
    assert floor == Decimal("8.25")
    assert all(Decimal(rate) >= floor for rate in PENALTY_RATES)


def test_a_rule_cites_late_payment_only_when_the_invoice_is_late():
    for set_name, built in build_all().items():
        for case, scenario in built:
            late = scenario.invoice.due_date < REFERENCE_DATE and case.decision == "approve"
            assert (case.rule == RULES["late"]) == late, (set_name, case.name)
