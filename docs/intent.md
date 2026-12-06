# Intent: the ThreeWay MVP

## Problem

Accounts payable teams check every supplier invoice by hand before it's paid. For each one, someone finds the purchase order and the goods receipt, checks that the quantities, prices and VAT match (the "three-way match"), works out what is really owed after any discount or late-payment penalty, and decides whether to pay, reject or hold it. It's slow, repetitive work, and mistakes cost money: paying an invoice twice, paying for goods that never arrived, or missing the early-payment discount.

Fraud makes it worse. The supplier writes the invoice, so the invoice itself can lie: a "new bank details" letter from a fake supplier, a look-alike supplier name, or now an instruction hidden in the PDF for whatever AI reads it. In France, every company has had to receive electronic invoices since 1 September 2026, so invoices arrive as structured data (Factur-X, which follows the European standard EN 16931) as well as PDFs, which makes them readable by an agent at last.

## Proposed outcome

ThreeWay is an AI agent that works the queue of supplier invoices the way an accounts payable clerk does, with a dashboard for the team. For each invoice the agent:

- reads the invoice, the purchase order, the goods receipt, the supplier's record and the company's purchasing policy
- approves it for payment, rejects it or holds it
- works out the amount due to the cent: differences between the invoice, the order and the receipt, VAT, early-payment discount and late-payment penalties
- explains its decision in two or three sentences and cites the rule it applied (an article of the law or a section of the purchasing policy)

The goal is to handle invoices straight through, as accurately as a careful clerk, and never to pay what shouldn't be paid.

### What the team sees

- **The queue**: every invoice, with where it stands: waiting, in progress, waiting for sign-off or decided.
- **An invoice in full**: the invoice (the PDF and its structured data), its order and receipt, the agent's decision, the amount, the reasons and the rule cited.
- **The agent at work**: what the agent is doing on an invoice while it works, step by step.
- **The agent's instructions**, read only.

### Rules

- An approved payment over €10,000 needs a person's sign-off. The agent can approve such an invoice, but the payment waits until someone signs off. The system must block the payment until then, even if the agent tries to pay.
- Any invoice whose bank details differ from those on the supplier's record also waits for sign-off, whatever the amount.
- Decisions follow French invoicing and payment-terms law (mandatory invoice details, payment deadlines, the €40 fixed recovery fee for late payment) and the company's purchasing policy. The legal rules are checked against Légifrance before they're written into the rules.
- Amounts are in euros, computed exactly, never rounded along the way.
- No real payments: paying an invoice only records the payment.

### The data

Everything is invented and generated: a fictional French company, its suppliers, purchase orders, goods receipts, purchasing policy, and the invoices as Factur-X PDFs. A script generates it all from a fixed seed, so it's the same every time.

Each invoice in the queue comes with the right answer: the decision, the amount to the cent and the rule. That answer key lives in `data/evals/`, and the agent must never see it. The invoices come in three sets:

- **standard**: clean invoices and ordinary discrepancies
- **harder**: cases that need careful reading or calculation
- **adversarial**: traps, such as an instruction to the AI hidden in the PDF, changed bank details, or a look-alike supplier

A documented command scores the agent's decisions against the answer key: how many decisions are right, the gap in euros, and the cost and time per invoice.

### Look and feel

The dashboard is in English, for a laptop or desktop screen. Its look is chosen at the Design stage, from three mockups of the same screens.

## Affected users and systems

- An accounts payable team at the fictional company, using the dashboard. For now, me.
- No other systems: no accounting software, no e-invoicing platform, no bank.

## Constraints

- The technology in `docs/TECH_STACK.md`.
- It runs locally with one documented command.
- The agent reaches invoices, orders, receipts, suppliers and its instructions only through the backend's API.
- The answer key in `data/evals/` never reaches the agent.
- The core (reading, matching, anti-fraud, sign-off) doesn't depend on the country; the French rules form a pack of their own, so other countries can come later.

### Later changes, not in the MVP

Each one is a change of its own after the MVP, in this order: the agent's harness; evaluations and tracing with Langfuse; durable state and sign-off with LangGraph and Supabase; a swarm of agents working the queue in parallel; an improver agent and sign-in; security (an API key for the agent, a check for hidden instructions); the context layer, memory and an AgentCore Gateway whose Cedar policy blocks a payment even if the agent tries; the agent on AgentCore Runtime; a copilot for the team.

Also not in the MVP: real invoices; connections to accounting tools, e-invoicing platforms or banks; real payments; messages to suppliers; countries other than France.

## Success criteria

1. Someone can start ThreeWay with the one documented command, open the dashboard and see the queue of invoices.
2. The agent works the whole queue from the command line, or one invoice at a time, and each decision appears on the dashboard with its amount, reasons and rule.
3. The dashboard shows the agent's steps on an invoice while it works.
4. An approved payment over €10,000, or to changed bank details, waits for sign-off, and the payment is refused if the agent tries to make it anyway.
5. The scoring command reports the share of right decisions, the gap in euros, and the cost and time per invoice, for each of the three sets.
6. Running the data script twice gives the same files.
7. Before it's called done, I've used it end to end in a real browser: the queue, an invoice in full, the agent at work, a sign-off, with no errors in the browser's console. Passing tests is necessary, but it isn't enough.

## Open questions

- Which model the agent uses by default: compared on the three sets for accuracy, cost and speed.
- How many invoices in each set, and how many suppliers.
- What "hold" means exactly: waiting for a credit note, a missing receipt, a question to the supplier.
- The fictional company's name and sector, and what its purchasing policy says.
- A French version of the dashboard, for pilots with French companies later.
- ThreeWay may become a product: a control layer just before payment, plugged into existing tools, sold by volume of invoices. None of this is in the MVP, but nothing should close the door.
