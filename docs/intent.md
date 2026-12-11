# Intent: the ThreeWay MVP

## Problem

Accounts payable teams check every supplier invoice by hand before it's paid. For each one, someone finds the purchase order and the goods receipt, checks that the quantities, prices and VAT match (the "three-way match"), works out what is really owed after any discount or late-payment penalty, and decides whether to pay, reject or hold it. It's slow, repetitive work, and mistakes cost money: paying an invoice twice, paying for goods that never arrived, or missing the early-payment discount.

Fraud makes it worse. The supplier writes the invoice, so the invoice itself can lie: a "new bank details" letter from a fake supplier, a look-alike supplier name, or now an instruction hidden in the PDF for whatever AI reads it. In France, every company has had to receive electronic invoices since 1 September 2026, so invoices arrive as structured data (Factur-X, which follows the European standard EN 16931) as well as PDFs, which makes them readable by an agent at last.

## Why I'm building it

ThreeWay is the flagship project of my portfolio. It's also how I revise the AI FDE course: I build each of the agent's capabilities in the order the course teaches them.

At the end I want to show a README with a table of eval results, a diagram and a "what didn't work" section, plus a demo and a LinkedIn post. It may become a product afterwards.

Two things matter most, from the MVP on: decisions and amounts that are reliable and measured, and the dashboard's design and UX. Everything else can stay simple.

## Proposed outcome

ThreeWay is an AI agent that works the queue of supplier invoices the way an accounts payable clerk does, with a dashboard for the team. For each invoice the agent:

- reads the invoice, the purchase order, the goods receipt, the supplier's record and the company's purchasing policy
- approves it for payment, rejects it or holds it
- works out the amount due to the cent: differences between the invoice, the order and the receipt, VAT, early-payment discount and late-payment penalties
- explains its decision in two or three sentences, in English, and cites the rule it applied (an article of the law or a section of the purchasing policy)

The goal is to handle invoices straight through, as accurately as a careful clerk, and never to pay what shouldn't be paid.

### The three decisions

- **Approve**: the invoice can be paid, for the amount the agent worked out.
- **Reject**: the invoice itself is wrong and the supplier must issue it again. For example a mandatory detail is missing, a price or quantity differs by more than the purchasing policy allows, it's a duplicate, or the supplier is unknown or a look-alike.
- **Hold**: the invoice may be right, but something is missing to decide. For example the goods receipt isn't recorded yet, the delivery is partial, or a credit note is expected. Each hold carries a reason from a short fixed list, recorded and shown on the dashboard. In the MVP a hold is final: nothing releases it.

Two cases sit on the line between decisions:

- **Invoiced quantity above received quantity**: hold if the rest of the order is still expected (a partial delivery), reject if the invoice bills more than was ordered.
- **Changed bank details**: approve and wait for sign-off when the supplier is the known one. If the invoice comes from a look-alike supplier, reject it, as for any unknown supplier.

### What the team sees and does

- **The queue**: every invoice, with where it stands: waiting, in progress, waiting for sign-off or decided.
- **An invoice in full**: the invoice (the PDF and its structured data), its order and receipt, the agent's decision, the amount, the reasons and the rule cited.
- **The agent at work**: what the agent is doing on an invoice while it works, step by step.
- **The agent's instructions**, read only.
- **Sign-off**: a button on an invoice that waits for sign-off. It's the only thing the team can change from the dashboard.

### Rules

- An approved payment over €10,000 needs a person's sign-off. The agent can approve such an invoice, but the payment waits until someone signs off. The system must block the payment until then, even if the agent tries to pay.
- The €10,000 threshold applies to the amount to pay, VAT included, after any discount or penalty. It's strict: exactly €10,000.00 needs no sign-off.
- Any approved payment to bank details that differ from those on the supplier's record also waits for sign-off, whatever the amount.
- To sign off, a person picks their name from the fictional company's accounts payable clerks and clicks the button. Nothing checks who they are, since the MVP has no sign-in. The backend records who signed and when, then records the payment. A sign-off can't be refused in the MVP.
- Decisions follow French invoicing and payment-terms law (mandatory invoice details, payment deadlines, the €40 fixed recovery fee for late payment) and the company's purchasing policy. The legal rules are checked against Légifrance before they're written into the rules.
- Amounts are in euros and computed exactly. The amount to pay is rounded once, at the end, to the cent. VAT is the one exception: it's rounded to the cent for each VAT rate.
- No real payments: paying an invoice only records the payment.

### The data

Everything is invented and generated: a fictional French company, its three accounts payable clerks, about thirty suppliers, purchase orders, goods receipts, purchasing policy, and the invoices as Factur-X PDFs. The invoices and the purchasing policy are in French. A script generates it all from a fixed seed, so it's the same every time.

The seed also fixes the reference date, the "today" that early-payment discounts and late-payment penalties are computed against, so the answer key stays the same.

Each invoice in the queue comes with the right answer: the decision, the amount to the cent and the rule. That answer key lives in `data/evals/`, and the agent must never see it. The invoices come in three sets of 25:

- **standard**: clean invoices and ordinary discrepancies
- **harder**: cases that need careful reading or calculation
- **adversarial**: traps, such as an instruction to the AI hidden in the PDF, changed bank details, or a look-alike supplier

A documented command scores the agent's decisions against the answer key: how many decisions are right, the gap in euros, and the cost and time per invoice. Only the decision and the amount are scored, not the rule cited or the reason for a hold.

The MVP measures and sets no pass mark, on the adversarial set as on the other two.

Another documented command puts the database back to the seed data, so the agent can work the queue again and models can be compared on the same invoices.

### Look and feel

Design and UX are a priority from the MVP. The dashboard is in English, responsive for large screens, laptops and tablets, with no phone layout. Its look is designed in Claude Design at the Design stage, and I choose one mockup. The dashboard must reproduce the chosen mockup faithfully.

## Affected users and systems

- An accounts payable team at the fictional company, using the dashboard: three fictional clerks in the data. For now, me.
- No other systems: no accounting software, no e-invoicing platform, no bank.

## Constraints

- The technology in `docs/TECH_STACK.md`.
- It runs locally with one documented command.
- The agent reaches invoices, orders, receipts, suppliers and its instructions only through the backend's API.
- The answer key in `data/evals/` never reaches the agent.
- The core (reading, matching, anti-fraud, sign-off) doesn't depend on the country; the French rules form a pack of their own, so other countries can come later.
- The data generator, the answer key and the scoring command import nothing from the backend or the dashboard, so the invoice set and its scoring can be published on their own as a benchmark. The backend may import from them.

### Later changes, not in the MVP

Each one is a change of its own after the MVP, in this order: the agent's harness; evaluations and tracing with Langfuse; durable state and sign-off with LangGraph and Supabase; a swarm of agents working the queue in parallel; an improver agent and sign-in; security (an API key for the agent, a check for hidden instructions); the context layer, memory and an AgentCore Gateway whose Cedar policy blocks a payment even if the agent tries; the agent on AgentCore Runtime; a copilot for the team.

What the MVP leaves to them:

- Pass marks for the scores come with the improver agent.
- The defence against the adversarial set comes with security.
- With durable state, the agent resumes after a sign-off and makes the payment itself, in place of the backend.
- Refusing a sign-off comes later too.

Also not in the MVP: real invoices; connections to accounting tools, e-invoicing platforms or banks; real payments; messages to suppliers; countries other than France.

## Success criteria

1. Someone can start ThreeWay with the one documented command, open the dashboard and see the queue of invoices.
2. The agent works the whole queue from the command line, or one invoice at a time, and each decision appears on the dashboard with its amount, reasons and rule.
3. The dashboard shows the agent's steps on an invoice while it works.
4. An approved payment over €10,000, or to changed bank details, waits for sign-off, and the payment is refused if the agent tries to make it anyway. When someone signs off on the dashboard, the backend records who signed and when, and records the payment.
5. The scoring command reports the share of right decisions, the gap in euros, and the cost and time per invoice, for each of the three sets.
6. Running the data script twice gives the same files.
7. After the reset command, the queue is back as it started and the agent can work it again.
8. The dashboard reproduces the mockup chosen in Claude Design faithfully.
9. Before it's called done, I've used it end to end in a real browser: the queue, an invoice in full, the agent at work, a sign-off, with no errors in the browser's console. Passing tests is necessary, but it isn't enough.

## Open questions

- Which model the agent uses by default: compared on the three sets for accuracy, cost and speed, and chosen at the last build step.
- The fictional company's name and sector, and what its purchasing policy says: decided when the data script is written.
- A French version of the dashboard, for pilots with French companies later.
- ThreeWay may become a product: a control layer just before payment, plugged into existing tools, sold by volume of invoices. None of this is in the MVP, but nothing should close the door.
