"""Runs every step in order and writes `data/`: the same bytes every time."""

import json
import random
from dataclasses import asdict
from datetime import date
from decimal import Decimal
from pathlib import Path

from datagen.cases import build_all
from datagen.cases.base import Case, Draw, Numbers, Scenario, answer, paid_before, with_invoice
from datagen.company import COMPANY, SEED
from datagen.invoice_pdf import invoice_pdf
from datagen.policy import policy_text
from datagen.suppliers import on_record

FIRST_ID = 366


def queue(seed: object, numbers: Numbers) -> list[tuple[str, Case, Scenario]]:
    """Every invoice in queue order. The sets are shuffled together, then ids are given."""
    entries = [
        (set_name, case, scenario)
        for set_name, built in build_all(seed, numbers).items()
        for case, scenario in built
    ]
    random.Random(f"{seed}/queue").shuffle(entries)
    return [
        (set_name, case, with_invoice(scenario, id=f"INV-{FIRST_ID + rank:04d}"))
        for rank, (set_name, case, scenario) in enumerate(entries)
    ]


def history(seed: object, numbers: Numbers) -> list[Scenario]:
    """The background of the payment history: for each supplier, none to four invoices already
    paid, each with its order and its receipt, that no invoice of the queue is tied to.

    They are built as the cases build the paid invoices they need, so nothing in a row, an
    order or a receipt says whether a case wrote it. Call it once the queue has its numbers.
    """
    draw = Draw(random.Random(f"{seed}/history"), numbers, on_record(seed))
    return [
        paid_before(draw, supplier)
        for supplier in draw.suppliers
        for _ in range(draw.rng.randint(0, 4))
    ]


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


def write(folder: Path, seed: int = SEED) -> None:
    """Write every file of `data/` into `folder`, as the seed gives them."""
    numbers = Numbers(seed)
    entries = queue(seed, numbers)
    scenarios = [scenario for _, _, scenario in entries]
    recorded = scenarios + history(seed, numbers)
    orders = [order for scenario in recorded for order in scenario.orders]
    receipts = [receipt for scenario in recorded for receipt in scenario.receipts]
    paid = [paid for scenario in recorded for paid in scenario.paid]
    key = [asdict(answer(set_name, case, scenario)) for set_name, case, scenario in entries]
    texts = {
        "company.json": _json(asdict(COMPANY)),
        "suppliers.json": _json(_rows(list(on_record(seed)), "id")),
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
