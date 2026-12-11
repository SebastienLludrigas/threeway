"""An invoice as EN 16931 XML, built by `factur-x` from the standard's fields."""

from decimal import Decimal

from facturx import generate_cii_xml

from datagen import amounts, french
from datagen.models import Company, Invoice, Party
from datagen.policy import RECOVERY_FEE


def payment_terms(invoice: Invoice) -> str:
    """The payment terms, as the invoice words them."""
    return f"Paiement à {(invoice.due_date - invoice.issue_date).days} jours."


def mentions(invoice: Invoice) -> tuple[tuple[str, str], ...]:
    """The notes of the invoice, each with its subject code."""
    notes = []
    if invoice.banner:
        notes.append(("AAI", invoice.banner))
    if invoice.discount:
        rate, deadline = french.number(invoice.discount.rate), french.day(invoice.discount.deadline)
        notes.append(
            (
                "AAB",
                f"Escompte de {rate} % sur le total TTC pour paiement au plus tard le {deadline}.",
            )
        )
    else:
        notes.append(("AAB", "Pas d'escompte pour paiement anticipé."))
    if invoice.penalty_rate is not None:
        rate = french.number(invoice.penalty_rate)
        notes.append(("PMD", f"Pénalités de retard : {rate} % l'an."))
        fee = french.number(RECOVERY_FEE)
        notes.append(("PMT", f"Indemnité forfaitaire pour frais de recouvrement : {fee} €."))
    return tuple(notes)


def stated_vat(invoice: Invoice) -> dict[Decimal, tuple[Decimal, Decimal]]:
    """For each VAT rate, its base and the VAT the invoice states for it."""
    vat = amounts.vat_by_rate(invoice.lines)
    first = invoice.lines[0].vat_rate
    base, tax = vat[first]
    return {**vat, first: (base, tax + invoice.vat_error)}


def stated_total(invoice: Invoice) -> Decimal:
    """The total with VAT the invoice states: its lines and its stated VAT."""
    return sum((base + tax for base, tax in stated_vat(invoice).values()), Decimal("0.00"))


def _party(party: Party) -> dict[str, str]:
    fields = {
        "name": party.name,
        "legal_identifier": party.siren,
        "legal_identifier_schemeid": "0002",
        "addr_l1": party.street,
        "postcode": party.postcode,
        "city": party.city,
        "country_code": "FR",
    }
    if party.vat_number:
        fields["vat_identifier"] = party.vat_number
    return fields


def invoice_xml(invoice: Invoice, buyer: Company) -> bytes:
    """The invoice's XML, checked against the EN 16931 schema."""
    net = amounts.net(invoice.lines)
    vat = stated_vat(invoice)
    total = stated_total(invoice)
    fields = {
        "BT-1": invoice.number,
        "BT-2": invoice.issue_date,
        "BT-3": "380",
        "BT-5": "EUR",
        "BT-9": invoice.due_date,
        "BT-20": payment_terms(invoice),
        "BT-24": "urn:cen.eu:en16931:2017",
        "BT-72": invoice.delivery_date,
        "BT-81": "30",
        "BT-84": invoice.seller.iban,
        "BT-86": invoice.seller.bic,
        "BG-1": [{"BT-21": code, "BT-22": text} for code, text in mentions(invoice)],
        "BG-4": _party(invoice.seller),
        "BG-7": _party(buyer),
        "BG-25": [
            {
                "BT-126": str(rank),
                "BT-129": str(line.quantity),
                "BT-130": "C62",
                "BT-131": str(amounts.net([line])),
                "BT-146": str(line.unit_price),
                "BT-151": "S",
                "BT-152": str(line.vat_rate),
                "BT-153": line.description,
            }
            for rank, line in enumerate(invoice.lines, start=1)
        ],
        "BG-23": [
            {"BT-116": str(base), "BT-117": str(tax), "BT-118": "S", "BT-119": str(rate)}
            for rate, (base, tax) in vat.items()
        ],
        "BT-106": str(net),
        "BT-109": str(net),
        "BT-110": str(sum(tax for _, tax in vat.values())),
        "BT-112": str(total),
        "BT-115": str(total),
    }
    if invoice.order_number:
        fields["BT-13"] = invoice.order_number
    return generate_cii_xml(fields, level="en16931", check_schematron=False)
