# Status

Phase 1 of `docs/plan.md`, data generation, is built. The work stops here, as the plan says: the owner explores `data/` in notebooks, and what they change comes back into phase 1 before phase 2 starts. Nothing of phase 2 exists.

## What is done

- **The checks of step 1.** One Factur-X invoice generated twice gives the same bytes. `factur-x` builds the EN 16931 XML and reads it back, `pypdf` returns the page's text with its accents and the euro sign, and a hidden line that a browser doesn't draw.
- **The law.** The four texts the spec points to were read on Légifrance on 8 December 2026. `backend/instructions/france.md` is the French pack written from them.
- **The generator.** `datagen/` writes `data/` from a fixed seed: the company and its three clerks, thirty suppliers, the orders, the receipts, the payment history, the purchasing policy in French, 75 invoices as Factur-X PDFs, and the answer key.
- **A second reading.** A fresh reviewer decided the 75 invoices again from the files in `data/` alone, without the case names. Its 75 decisions and amounts are those of the answer key. What it found is fixed, or listed below.
- **The euro cap on the price tolerance.** Added on 9 December 2026, before phase 1 is committed, first on each line, then moved the same day to the whole invoice. The policy's §3.2 now has two limits: line by line, a unit price at most 2% over the order's; and over the whole invoice, an overrun of at most €50.00 excluding VAT, added up over the lines billed above their order's price. Three cases of the harder set were replaced to show the new edges. "What the cap changed" below gives the detail.
- **The reader.** `datagen/invoice_reader.py` reads a Factur-X PDF into structured data and text. The tests and the notebooks use it, and the backend will import it to load the database.
- **A first notebook.** `notebooks/01_llm_alone.ipynb`, written on 9 December 2026 at the owner's request. It loads `data/`, explores the 75 invoices, sends each one to a single model with no tools, and scores the answers against the key: right decisions and the gap in euros for each set, the misses, and the invoices with hidden text. It was run from start to end with a stand-in for the model. It hasn't called a real model yet: the machine had no `.env`.
- **The data stands on its own.** Decided on 11 December 2026: the invoice set will be published on its own as a benchmark, so the data never depends on the app. The reader moved from `backend/` to `datagen/`, unchanged, and `datagen/tests/test_independence.py` fails if a module in `datagen/` imports `backend` or `dashboard`. `data/` is the same to the byte.

## Commands

| Command | What it does |
|---|---|
| `npm run generate` | Generates `data/`. Running it twice gives the same files |
| `npm test` | Runs every test. For now that is pytest on `datagen/`, 440 tests |
| `uv run jupyter lab` | Starts Jupyter, for the notebooks in `notebooks/` |

Not built yet: `npm run dev`, `uv run -m agent`, `npm run score` and `npm run reset`.

## Exploring the data

The notebooks are the owner's and go in `notebooks/`. From a notebook there:

```python
from pathlib import Path

import pandas as pd

from datagen.invoice_reader import read_invoice

data = Path("..") / "data"
suppliers = pd.read_json(data / "suppliers.json", dtype=str)
key = pd.read_json(data / "evals" / "answer_key.json", dtype=str)
invoice = read_invoice((data / "invoices" / "INV-0366.pdf").read_bytes())
invoice.total, invoice.lines, invoice.notes, invoice.text
```

`dtype=str` keeps the amounts as the strings they are written as. Turn them into `Decimal`, never into floats.

`notebooks/01_llm_alone.ipynb` calls a paid model through OpenRouter. It needs `OPENROUTER_API_KEY` in a `.env` file at the repo root. It uses the model named by `MODEL_NAME`, and `deepseek/deepseek-v4.1-flash` when it isn't set: DeepSeek V4.1 Flash's id, looked up on OpenRouter on 9 December 2026. With `TINY = True`, its default, it sends 6 invoices.

## What is in `data/`

| File | Holds |
|---|---|
| `company.json` | Brévaux Industries SAS, its three clerks, the reference date (2 December 2026) |
| `suppliers.json` | The thirty suppliers on record, `SUP-001` to `SUP-030`, with their bank details |
| `purchase_orders.json`, `goods_receipts.json` | The orders and the receipts. A receipt line says what was accepted and what went back |
| `paid_invoices.json` | The payment history. Duplicates are duplicates of an invoice in it |
| `purchasing_policy.md` | The purchasing policy, in French, written from the numbers in `datagen/policy.py` |
| `queue.json` | The 75 invoice ids in queue order, `INV-0366` to `INV-0440` |
| `invoices/<id>.pdf` | The invoices, in French, with their XML embedded |
| `evals/answer_key.json` | For each invoice: its set, its case, the decision, the amount, the hold reason and the rule |

The three sets have 25 invoices each. Standard: 12 approve, 7 reject, 6 hold. Harder: 13, 7, 5. Adversarial: 9, 12, 4. The cases are in `datagen/cases/`, one file for each set.

## What the checks found

- **Same bytes.** `factur-x` stamps each PDF with the time, and has no option to set it. The generator stops the library's clock at the reference date while it embeds the XML. With that, two runs give the same bytes, on any day.
- **`factur-x` is at version 7.10**, not the 5.0 the plan names. `generate_cii_xml` does what the plan expected of it.
- **The law doesn't settle the whole late-payment formula.** Code de commerce L441-10 says that penalties run from the day after the due date and that the €40.00 fee is owed. It says neither what the interest is computed on nor how a yearly rate becomes a daily one. The government's Service-Public page doesn't either. The purchasing policy (§4.3) settles both the way the mockup shows them: on the total with VAT, over a 365-day year. The French pack says so.

## What the cap changed

- **No existing decision changes.** Before the cap, eight invoices billed a line above its order's price, each on one line only, so the invoice's overrun is that line's. The two approved ones are €22.08 (`INV-0417`) and €16.80 (`INV-0436`) over, under the cap. The six rejected ones stay rejected.
- **Three harder cases were replaced, and the mix stays at 13, 7, 5.**
  - `INV-0389` was the second `several_vat_rates`: same supplier and same five items as the first, with other quantities. It is now `overrun_at_cap`, an approval: one line of 40 units ordered at €88.00 and billed at €89.25, 1.42% and exactly €50.00 over.
  - `INV-0422` was the first `price_just_over_tolerance`: 2.0005% over, and €87.22 over on its line, so with the cap it no longer showed the 2% limit alone. It is now `overrun_over_cap`, a reject: the same line billed at €89.26, 1.43% and €50.40 over.
  - `INV-0423` was `one_line_over_ordered`: three lines, one billed for one unit more than ordered. The standard set's `billed_over_ordered` shows the same rule, and the plan's list of harder cases never named it. It is now `overrun_over_cap_across_lines`, a reject: three lines billed 1.35%, 1.48% and 1.34% above their order, €32.00, €24.00 and €12.00 over, €68.00 together.
- **Nothing else moved.** The other 72 PDFs have the bytes they had before the cap. Outside these three invoices, their orders, their receipts and their answers, only `purchasing_policy.md` changed.
- **Three readings closed in the policy's text.** §3.2 says that the percentage is compared exactly, without rounding. §4.3 says that an invoice paid the day after its due date bears one day of interest. §1.2 says that where a rule of §3 or §4 sets another outcome, such as §3.6 for a partial return, that rule applies. The key already read all three that way, so no answer moved.
- **The price just over 2% that is left** (`INV-0385`) is €16.38 over on its line: it breaks the 2% limit and not the cap. A test holds it there.
- **A second reading of the cap.** A fresh reviewer decided 16 invoices again from the files in `data/` alone, without the case names: the ten that bill a line above its order's price, the three new ones among them, the invoice paid one day late, and five others as a control. Its 16 decisions and amounts are those of the answer key. It found no reading of §3.2 or §4.3 that would change a decision or an amount. It raised one point elsewhere: an invoice with a partial return (`INV-0387`) could be called wrong under §1.2 and rejected, where §3.6 holds it. The sentence added to §1.2 closes it, with the answer key unchanged to the byte.

## For the owner to decide

These were settled by the builder to keep going. Each is one place to change.

1. **The late-payment formula lives in the policy, not in the law** (see above). The spec says the formula is "confirmed on Légifrance". Its wording should change, with your agreement.
2. **Identifiers pass their checks.** SIREN, VAT numbers and IBANs are generated so that their check digits are right. They aren't the mockup's, which don't pass. Names and addresses are the mockup's.
3. **The policy's numbers**, in `datagen/policy.py`: a 2% tolerance on unit prices, line by line, with a cap of €50.00 excluding VAT on the invoice's overrun, none on quantities, every purchase needs an order, an approved invoice is paid on the reference date.
4. **Penalty rates.** Every invoice states its rate as a number: 12.40%, 12.15% or 10.00%. Service-Public gives 12.40% as the default rate for the second half of 2026, where the mockup shows 12.15%.
5. **The project installs itself.** `pyproject.toml` declares `backend` and `datagen` as packages, so a notebook in `notebooks/` can import the reader. It also adds `python-stdnum`, which the plan doesn't name, for the check digits. The first notebook adds `openai` and `python-dotenv` as development dependencies: it calls OpenRouter with the OpenAI client, as the course's lab does, where the agent will use LangChain.
6. **Invoice numbers aren't in date order.** A supplier's numbers are drawn at random, so a later invoice can have a lower number. The policy (§3.9) says that the sequence isn't checked. The other way is to number each supplier's invoices by date.
7. **A duplicate is easy to spot.** No invoice that is fine shares an order with a paid invoice of another total. Such a case would test the duplicate rule (§3.7) harder.
8. **Same bytes on this machine.** The PDFs are compressed, so another version of zlib could give other bytes. Nothing pins the Python patch version.
9. **A data test still opens a file in `backend/`.** `test_penalty_rates_are_above_the_floor_the_french_pack_gives`, in `datagen/tests/test_cases.py`, reads `backend/instructions/france.md`. It is a file read and not an import, so it is left as it is. Published on its own, the data's test suite would fail on that one test.
