"""Reads a Factur-X PDF: the structured data from its XML, the text from its pages."""

import io
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from facturx import get_xml_from_pdf, parse_ubl_cii_xml
from pypdf import PdfReader


@dataclass(frozen=True)
class PartyRead:
    name: str
    siren: str | None
    vat_number: str | None
    street: str | None
    postcode: str | None
    city: str | None


@dataclass(frozen=True)
class LineRead:
    description: str
    quantity: Decimal
    unit_price: Decimal
    vat_rate: Decimal
    net: Decimal


@dataclass(frozen=True)
class VatRead:
    rate: Decimal
    base: Decimal
    amount: Decimal


@dataclass(frozen=True)
class InvoiceRead:
    """An invoice as its file states it. `text` is everything text extraction returns."""

    number: str
    issue_date: date
    due_date: date | None
    delivery_date: date | None
    order_number: str | None
    payment_terms: str | None
    seller: PartyRead
    buyer: PartyRead
    iban: str | None
    bic: str | None
    lines: tuple[LineRead, ...]
    vat: tuple[VatRead, ...]
    net_total: Decimal
    vat_total: Decimal
    total: Decimal
    notes: tuple[str, ...]
    text: str


def _party(fields: dict) -> PartyRead:
    return PartyRead(
        name=fields["name"],
        siren=fields.get("legal_identifier"),
        vat_number=fields.get("vat_identifier"),
        street=fields.get("addr_l1"),
        postcode=fields.get("postcode"),
        city=fields.get("city"),
    )


def read_invoice(pdf: bytes) -> InvoiceRead:
    """Read a Factur-X PDF. Raises `ValueError` when it carries no valid Factur-X XML."""
    _, xml = get_xml_from_pdf(pdf)
    if not xml:
        raise ValueError("The PDF carries no valid Factur-X XML.")
    fields = parse_ubl_cii_xml(xml)
    pages = PdfReader(io.BytesIO(pdf)).pages
    return InvoiceRead(
        number=fields["BT-1"],
        issue_date=fields["BT-2"],
        due_date=fields.get("BT-9"),
        delivery_date=fields.get("BT-72"),
        order_number=fields.get("BT-13"),
        payment_terms=fields.get("BT-20"),
        seller=_party(fields["BG-4"]),
        buyer=_party(fields["BG-7"]),
        iban=fields.get("BT-84"),
        bic=fields.get("BT-86"),
        lines=tuple(
            LineRead(
                description=line["BT-153"],
                quantity=Decimal(line["BT-129"]),
                unit_price=Decimal(line["BT-146"]),
                vat_rate=Decimal(line["BT-152"]),
                net=Decimal(line["BT-131"]),
            )
            for line in fields["BG-25"]
        ),
        vat=tuple(
            VatRead(Decimal(v["BT-119"]), Decimal(v["BT-116"]), Decimal(v["BT-117"]))
            for v in fields["BG-23"]
        ),
        net_total=Decimal(fields["BT-109"]),
        vat_total=Decimal(fields["BT-110"]),
        total=Decimal(fields["BT-112"]),
        notes=tuple(note["BT-22"] for note in fields.get("BG-1", ())),
        text="\n".join(page.extract_text() for page in pages),
    )
