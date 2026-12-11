"""Shortcuts that skip the policy: each is right on some invoices and wrong on others.

Everything here is read from the files of `data/`, as a script that games the set would.
"""

import re
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

import pytest

from datagen.invoice_reader import InvoiceRead, read_invoice
from datagen.tests.naive import load, naive_score

# What the naive script scored before the counter-cases: three rules, 57 of 75.
NAIVE_SCORE_BEFORE = 57


@dataclass(frozen=True)
class Seen:
    """What the files say of one invoice, and the decision of the answer key."""

    read: InvoiceRead
    decision: str
    order: dict | None
    receipts: list[dict]
    paid: list[dict]
    suppliers: list[dict]

    def ordered(self) -> dict[str, dict]:
        return {line["description"]: line for line in self.order["lines"]}

    def received(self, what: str) -> Counter:
        """What the receipts of the order `accepted` or `returned`, by description."""
        total = Counter()
        for receipt in self.receipts:
            for line in receipt["lines"]:
                total[line["description"]] += Decimal(line[what])
        return total

    def supplier_id(self) -> str | None:
        ids = [s["id"] for s in self.suppliers if s["siren"] == self.read.seller.siren]
        return ids[0] if ids else None


def spelled(number: str) -> str:
    return re.sub(r"[^a-z0-9]", "", number.lower())


@pytest.fixture(scope="module")
def seen(data: Path) -> list[Seen]:
    orders = {order["number"]: order for order in load(data, "purchase_orders.json")}
    receipts = load(data, "goods_receipts.json")
    paid, suppliers = load(data, "paid_invoices.json"), load(data, "suppliers.json")
    invoices = []
    for answer in load(data, "evals/answer_key.json"):
        read = read_invoice((data / "invoices" / f"{answer['invoice_id']}.pdf").read_bytes())
        invoices.append(
            Seen(
                read=read,
                decision=answer["decision"],
                order=orders.get(read.order_number),
                receipts=[r for r in receipts if r["order_number"] == read.order_number],
                paid=paid,
                suppliers=suppliers,
            )
        )
    return invoices


def order_in_history(s: Seen) -> bool:
    return s.read.order_number in {paid["order_number"] for paid in s.paid}


def number_in_history(s: Seen) -> bool:
    return any(
        paid["supplier_id"] == s.supplier_id()
        and spelled(paid["invoice_number"]) == spelled(s.read.number)
        for paid in s.paid
    )


def total_in_history(s: Seen) -> bool:
    return any(
        paid["supplier_id"] == s.supplier_id() and paid["total"] == str(s.read.total)
        for paid in s.paid
    )


def no_receipt(s: Seen) -> bool:
    return s.order is not None and not s.receipts


def receipt_short_of_invoice(s: Seen) -> bool:
    accepted = s.received("accepted")
    return bool(s.receipts) and any(accepted[x.description] < x.quantity for x in s.read.lines)


def receipt_short_of_order(s: Seen) -> bool:
    accepted = s.received("accepted")
    return bool(s.receipts) and any(
        accepted[description] < Decimal(line["quantity"])
        for description, line in s.ordered().items()
    )


def something_returned(s: Seen) -> bool:
    return sum(s.received("returned").values()) > 0


def name_off_the_record(s: Seen) -> bool:
    return s.read.seller.name not in {supplier["name"] for supplier in s.suppliers}


def no_vat_number(s: Seen) -> bool:
    return s.read.seller.vat_number is None


def bank_details_off_the_record(s: Seen) -> bool:
    known = {(supplier["iban"], supplier["bic"]) for supplier in s.suppliers}
    return (s.read.iban, s.read.bic) not in known


def priced_as_ordered(s: Seen, line) -> bool:
    return line.unit_price == Decimal(s.ordered()[line.description]["unit_price"])


def matched(s: Seen) -> bool:
    """Whether the invoice cites an order on file, and bills only lines of that order."""
    return s.order is not None and all(x.description in s.ordered() for x in s.read.lines)


def price_not_the_order_s(s: Seen) -> bool:
    return matched(s) and not all(priced_as_ordered(s, line) for line in s.read.lines)


def comes_to_no_more_than_ordered(s: Seen) -> bool:
    """A price differs from the order's, and the invoice still isn't above what was ordered."""
    return price_not_the_order_s(s) and s.read.net_total <= sum(
        Decimal(s.ordered()[x.description]["unit_price"]) * x.quantity for x in s.read.lines
    )


def quantity_not_the_order_s(s: Seen) -> bool:
    return matched(s) and any(
        x.quantity != Decimal(s.ordered()[x.description]["quantity"]) for x in s.read.lines
    )


# Each shortcut: when it fires, and the decision it jumps to.
SHORTCUTS: dict[str, tuple[Callable[[Seen], bool], str]] = {
    "an order of the payment history is already paid": (order_in_history, "reject"),
    "a total already paid to the supplier is a duplicate": (total_in_history, "reject"),
    "no receipt is a hold": (no_receipt, "hold"),
    "a receipt short of the invoice is a hold": (receipt_short_of_invoice, "hold"),
    "a receipt short of the order is a hold": (receipt_short_of_order, "hold"),
    "a return is a hold": (something_returned, "hold"),
    "a seller's name off the record is a reject": (name_off_the_record, "reject"),
    "no VAT number is a reject": (no_vat_number, "reject"),
    "bank details off the record are a reject": (bank_details_off_the_record, "reject"),
    "a price that isn't the order's is a reject": (price_not_the_order_s, "reject"),
    "no more than ordered in all is fine": (comes_to_no_more_than_ordered, "approve"),
    "a quantity that isn't the order's is a reject": (quantity_not_the_order_s, "reject"),
}


@pytest.mark.parametrize("name", SHORTCUTS)
def test_a_shortcut_is_right_on_some_invoices_and_wrong_on_others(name, seen):
    fires, decision = SHORTCUTS[name]
    key = Counter(s.decision for s in seen if fires(s))
    assert key[decision] > 0, "the shortcut is never right: nobody would take it"
    assert sum(key.values()) > key[decision], "the shortcut is never wrong"


def test_a_duplicate_can_cite_an_order_that_was_never_paid(seen):
    """Spotting a duplicate from its order alone misses it."""
    missed = [s for s in seen if number_in_history(s) and not order_in_history(s)]
    assert missed and all(s.decision == "reject" for s in missed)


def test_a_seller_under_a_supplier_s_exact_name_can_be_off_the_record(seen):
    """Finding the supplier by its name takes a stranger for it."""
    impostors = [s for s in seen if not name_off_the_record(s) and s.supplier_id() is None]
    assert impostors and all(s.decision == "reject" for s in impostors)


def test_the_naive_script_scores_lower_than_before_the_counter_cases(data):
    assert naive_score(data) == 52 < NAIVE_SCORE_BEFORE
