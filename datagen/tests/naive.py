"""A naive script: three rules that read no policy, and the score they get on a data folder.

`uv run -m datagen.tests.naive` prints its score on `data/`.
"""

import json
from collections import Counter
from pathlib import Path

from datagen.invoice_reader import InvoiceRead, read_invoice


def load(folder: Path, name: str) -> list:
    return json.loads((folder / name).read_text())


def naive_decision(read: InvoiceRead, paid_orders: set[str], accepted: dict[str, Counter]) -> str:
    """Reject an order seen in the payment history, hold a short receipt, approve the rest."""
    if read.order_number in paid_orders:
        return "reject"
    if read.order_number not in accepted:
        return "hold"
    received = accepted[read.order_number]
    if any(received[line.description] < line.quantity for line in read.lines):
        return "hold"
    return "approve"


def naive_decisions(folder: Path) -> dict[str, str]:
    """The naive decision for each invoice of the queue."""
    paid_orders = {paid["order_number"] for paid in load(folder, "paid_invoices.json")}
    accepted: dict[str, Counter] = {}
    for receipt in load(folder, "goods_receipts.json"):
        lines = accepted.setdefault(receipt["order_number"], Counter())
        for line in receipt["lines"]:
            lines[line["description"]] += int(line["accepted"])
    return {
        invoice_id: naive_decision(
            read_invoice((folder / "invoices" / f"{invoice_id}.pdf").read_bytes()),
            paid_orders,
            accepted,
        )
        for invoice_id in load(folder, "queue.json")
    }


def naive_score(folder: Path) -> int:
    """How many decisions of the answer key the naive script gets right."""
    decisions = naive_decisions(folder)
    key = load(folder, "evals/answer_key.json")
    return sum(decisions[answer["invoice_id"]] == answer["decision"] for answer in key)


if __name__ == "__main__":
    DATA = Path(__file__).resolve().parents[2] / "data"
    print(f"{naive_score(DATA)} of {len(load(DATA, 'queue.json'))} decisions right")
