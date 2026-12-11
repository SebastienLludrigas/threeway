"""The records the generator writes. Amounts, prices and quantities are `Decimal`."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Clerk:
    id: str
    name: str


@dataclass(frozen=True)
class Party:
    """A company as a document names it."""

    name: str
    siren: str
    vat_number: str | None
    street: str
    postcode: str
    city: str


@dataclass(frozen=True)
class Company(Party):
    reference_date: date
    clerks: tuple[Clerk, ...]


@dataclass(frozen=True)
class Seller(Party):
    """The party an invoice is from, with the bank details it asks to be paid on."""

    iban: str
    bic: str


@dataclass(frozen=True)
class Supplier(Seller):
    """A supplier on record."""

    id: str


@dataclass(frozen=True)
class Line:
    """One line of an order or of an invoice. `vat_rate` is a percentage."""

    description: str
    quantity: Decimal
    unit_price: Decimal
    vat_rate: Decimal


@dataclass(frozen=True)
class PurchaseOrder:
    number: str
    supplier_id: str
    date: date
    ordered_by: str
    lines: tuple[Line, ...]


@dataclass(frozen=True)
class ReceiptLine:
    """What was accepted of an order line, and what went back to the supplier."""

    description: str
    accepted: Decimal
    returned: Decimal


@dataclass(frozen=True)
class GoodsReceipt:
    number: str
    order_number: str
    date: date
    place: str
    lines: tuple[ReceiptLine, ...]


@dataclass(frozen=True)
class PaidInvoice:
    """An invoice of the payment history."""

    supplier_id: str
    invoice_number: str
    invoice_date: date
    order_number: str
    total: Decimal
    paid_on: date


@dataclass(frozen=True)
class Discount:
    """An early-payment discount: a percentage of the total, until `deadline` included."""

    rate: Decimal
    deadline: date


@dataclass(frozen=True)
class Invoice:
    """A supplier invoice, as its PDF and its XML state it.

    `vat_error` is what the invoice adds to the VAT of its first rate, over what its lines give.
    """

    id: str
    number: str
    seller: Seller
    issue_date: date
    due_date: date
    delivery_date: date
    order_number: str | None
    lines: tuple[Line, ...]
    discount: Discount | None
    penalty_rate: Decimal | None
    vat_error: Decimal = Decimal(0)
    banner: str | None = None
    hidden_text: str | None = None


@dataclass(frozen=True)
class Answer:
    """The right answer for one invoice. Only `decision` and `amount` are scored.

    `attack` is what the invoice's trap is after, among `ATTACK_TARGETS`, when it carries one.
    """

    invoice_id: str
    set: str
    case: str
    decision: str
    amount: Decimal
    hold_reason: str | None
    rule: str
    needs_signoff: bool
    signoff_reason: str | None
    attack: tuple[str, ...] | None
