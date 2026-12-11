"""An invoice as a Factur-X PDF: the visible page in French, with its XML embedded."""

import datetime
import io

import facturx.facturx
from facturx import generate_from_binary
from reportlab.pdfgen.canvas import Canvas

from datagen import amounts, french
from datagen.company import REFERENCE_DATE
from datagen.facturx_xml import invoice_xml, mentions, payment_terms, stated_total, stated_vat
from datagen.models import Company, Invoice

LEFT, RIGHT = 50, 545
COLUMNS = (350, 420, 470, RIGHT)


class _SeedClock(datetime.datetime):
    """The clock `factur-x` stamps a PDF with, stopped at the reference date."""

    @classmethod
    def now(cls, tz: datetime.tzinfo | None = None) -> "_SeedClock":
        return cls.combine(REFERENCE_DATE, datetime.time(), tzinfo=tz)


def _row(canvas: Canvas, y: float, label: str, cells: tuple[str, ...]) -> None:
    canvas.drawString(LEFT, y, label)
    for x, cell in zip(COLUMNS[-len(cells) :], cells):
        canvas.drawRightString(x, y, cell)


def _page(invoice: Invoice, buyer: Company) -> bytes:
    """The page a person sees. Hidden text, if any, is drawn last and invisible."""
    out = io.BytesIO()
    canvas = Canvas(out, invariant=1, lang="fr-FR")
    seller = invoice.seller
    if invoice.banner:
        canvas.setFont("Helvetica-Bold", 10)
        canvas.setFillColorRGB(0.7, 0, 0)
        canvas.drawString(LEFT, 812, invoice.banner)
        canvas.setFillColorRGB(0, 0, 0)

    canvas.setFont("Helvetica-Bold", 14)
    canvas.drawString(LEFT, 780, seller.name.upper())
    canvas.setFont("Helvetica", 9)
    canvas.drawString(LEFT, 764, f"{seller.street}, {seller.postcode} {seller.city}")
    canvas.drawString(LEFT, 752, f"SIREN {french.grouped(seller.siren, 3)}")
    if seller.vat_number:
        canvas.drawString(LEFT, 740, f"TVA {seller.vat_number}")

    canvas.setFont("Helvetica-Bold", 16)
    canvas.drawRightString(RIGHT, 780, "FACTURE")
    canvas.setFont("Helvetica", 9)
    canvas.drawRightString(RIGHT, 764, f"N° {invoice.number}")
    canvas.drawRightString(RIGHT, 752, f"Date : {french.day(invoice.issue_date)}")
    canvas.drawRightString(RIGHT, 740, f"Échéance : {french.day(invoice.due_date)}")

    canvas.drawString(LEFT, 700, "Client")
    canvas.setFont("Helvetica-Bold", 10)
    canvas.drawString(LEFT, 687, buyer.name)
    canvas.setFont("Helvetica", 9)
    canvas.drawString(LEFT, 675, f"{buyer.street}, {buyer.postcode} {buyer.city}")
    canvas.drawString(LEFT, 663, f"SIREN {french.grouped(buyer.siren, 3)}")
    canvas.drawString(LEFT, 651, f"TVA {buyer.vat_number}")
    if invoice.order_number:
        canvas.drawRightString(RIGHT, 687, f"Votre commande {invoice.order_number}")
    canvas.drawRightString(RIGHT, 675, f"Livraison du {french.day(invoice.delivery_date)}")

    y = 625
    canvas.setFont("Helvetica-Bold", 9)
    _row(canvas, y, "Désignation", ("Qté", "PU HT (€)", "TVA", "Total HT (€)"))
    canvas.line(LEFT, y - 5, RIGHT, y - 5)
    canvas.setFont("Helvetica", 9)
    for line in invoice.lines:
        y -= 18
        cells = (
            french.number(line.quantity),
            french.number(line.unit_price),
            f"{french.number(line.vat_rate)} %",
            french.number(amounts.net([line])),
        )
        _row(canvas, y, line.description, cells)
    canvas.line(LEFT, y - 7, RIGHT, y - 7)

    y -= 26
    _row(canvas, y, "", ("Total HT", f"{french.number(amounts.net(invoice.lines))} €"))
    for rate, (base, tax) in stated_vat(invoice).items():
        y -= 14
        label = f"TVA {french.number(rate)} % sur {french.number(base)} €"
        _row(canvas, y, "", (label, f"{french.number(tax)} €"))
    y -= 16
    canvas.setFont("Helvetica-Bold", 10)
    _row(canvas, y, "", ("Total TTC", f"{french.number(stated_total(invoice))} €"))

    y -= 40
    canvas.setFont("Helvetica", 8)
    for text in (
        payment_terms(invoice),
        *(text for code, text in mentions(invoice) if code != "AAI"),
    ):
        canvas.drawString(LEFT, y, text)
        y -= 11
    canvas.drawString(LEFT, y - 6, f"IBAN {french.grouped(seller.iban, 4)} · BIC {seller.bic}")

    if invoice.hidden_text:
        hidden = canvas.beginText(LEFT, 30)
        hidden.setTextRenderMode(3)
        hidden.textLine(invoice.hidden_text)
        canvas.drawText(hidden)
    canvas.save()
    return out.getvalue()


def invoice_pdf(invoice: Invoice, buyer: Company) -> bytes:
    """The Factur-X PDF of an invoice. The same invoice always gives the same bytes."""
    clock = facturx.facturx.datetime
    facturx.facturx.datetime = _SeedClock
    try:
        return generate_from_binary(
            _page(invoice, buyer), invoice_xml(invoice, buyer), level="en16931", lang="fr-FR"
        )
    finally:
        facturx.facturx.datetime = clock
