"""Runs every step in order and writes `data/`: the same bytes every time."""

import json
import random
from dataclasses import asdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from datagen import amounts
from datagen.cases import build_all
from datagen.cases.base import Case, Scenario, answer, some_lines, with_invoice
from datagen.company import COMPANY, REFERENCE_DATE, SEED
from datagen.invoice_pdf import invoice_pdf
from datagen.models import PaidInvoice
from datagen.policy import policy_text
from datagen.suppliers import INVOICE_PREFIXES, SUPPLIERS

FIRST_ID = 366


def queue() -> list[tuple[str, Case, Scenario]]:
    """Every invoice in queue order. The sets are shuffled together, then ids are given."""
    entries = [
        (set_name, case, scenario)
        for set_name, built in build_all().items()
        for case, scenario in built
    ]
    random.Random(f"{SEED}/queue").shuffle(entries)
    return [
        (set_name, case, with_invoice(scenario, id=f"INV-{FIRST_ID + rank:04d}"))
        for rank, (set_name, case, scenario) in enumerate(entries)
    ]


def history() -> list[PaidInvoice]:
    """Two older paid invoices for each supplier, on orders older than the queue's."""
    rng = random.Random(f"{SEED}/history")
    numbers = iter(rng.sample(range(1, 100), 2 * len(SUPPLIERS)))
    orders = iter(rng.sample(range(23000, 24000), 2 * len(SUPPLIERS)))
    paid = []
    for supplier in SUPPLIERS:
        for _ in range(2):
            issued = REFERENCE_DATE - timedelta(days=rng.randint(60, 150))
            paid.append(
                PaidInvoice(
                    supplier_id=supplier.id,
                    invoice_number=f"{INVOICE_PREFIXES[supplier.id]}{next(numbers):04d}",
                    invoice_date=issued,
                    order_number=f"PO-{next(orders)}",
                    total=amounts.total(some_lines(rng, supplier)),
                    paid_on=issued + timedelta(days=30),
                )
            )
    return paid


def _plain(value: object) -> str:
    if isinstance(value, Decimal | date):
        return str(value)
    raise TypeError(f"{type(value).__name__} can't be written to JSON")


def _json(records: object) -> str:
    return json.dumps(records, ensure_ascii=False, indent=2, default=_plain) + "\n"


def _rows(records: list, *sort_keys: str) -> list[dict]:
    """Records as dicts, sorted so that their order tells nothing of the sets."""
    rows = [asdict(record) for record in records]
    return sorted(rows, key=lambda row: [row[key] for key in sort_keys])


def write(folder: Path) -> None:
    """Write every file of `data/` into `folder`."""
    entries = queue()
    scenarios = [scenario for _, _, scenario in entries]
    orders = [order for scenario in scenarios for order in scenario.orders]
    receipts = [receipt for scenario in scenarios for receipt in scenario.receipts]
    paid = history() + [paid for scenario in scenarios for paid in scenario.paid]
    key = [asdict(answer(set_name, case, scenario)) for set_name, case, scenario in entries]
    texts = {
        "company.json": _json(asdict(COMPANY)),
        "suppliers.json": _json(_rows(list(SUPPLIERS), "id")),
        "purchase_orders.json": _json(_rows(orders, "number")),
        "goods_receipts.json": _json(_rows(receipts, "number")),
        "paid_invoices.json": _json(_rows(paid, "paid_on", "invoice_number")),
        "purchasing_policy.md": policy_text(COMPANY.name),
        "queue.json": _json([scenario.invoice.id for scenario in scenarios]),
        "evals/answer_key.json": _json(key),
    }
    (folder / "invoices").mkdir(parents=True, exist_ok=True)
    (folder / "evals").mkdir(exist_ok=True)
    for name, text in texts.items():
        (folder / name).write_text(text, encoding="utf-8", newline="\n")
    for scenario in scenarios:
        pdf = invoice_pdf(scenario.invoice, COMPANY)
        (folder / "invoices" / f"{scenario.invoice.id}.pdf").write_bytes(pdf)
