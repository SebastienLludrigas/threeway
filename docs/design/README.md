# ThreeWay dashboard — the Desk mockup

Static HTML and CSS for the MVP dashboard (spec D1–D6), made in Claude Design. Seven screens share one stylesheet, and every screen works in light and dark mode. The dashboard reproduces this mockup.

## The screens

| File | Screen |
|---|---|
| `queue.html` | The invoice queue: invoices in every status, the status bar, filters and the live indicator |
| `queue-loading.html` | The queue while it loads: skeleton rows, a "Loading the queue…" line, filters disabled |
| `queue-empty.html` | No invoices in the queue: every count at 0, a link to the agent's instructions, a hint about loading the test data |
| `queue-error.html` | The queue couldn't be loaded: nothing was recorded, a "Try again" button, an automatic retry countdown, "Technical details" that open on click, and the live indicator in red ("Live updates paused") |
| `invoice.html` | Invoice #0429 waiting for sign-off: PDF, three-way match, order, receipt, bank check, decision, amount, rule, sign-off with the clerk picker |
| `invoice-decided.html` | Invoice #0432 (Électricité Vidal & Cie), approved and paid late: €4,120.80 + €39.78 interest (29 days at 12.15%) + €40.00 recovery fee = €4,200.58. A green payment bar replaces the sign-off |
| `agent.html` | Invoice #0435 with the agent at work, step by step, beside the read-only instructions |
| `styles.css` | Everything the screens need. No framework, no build step |

Links between pages: decided invoices in the queue and in the side list open `invoice-decided.html`, the invoice in progress opens `agent.html`.

Not drawn: loading, empty and error states for the invoice and agent screens, and a rejected or held invoice.

## Desk

- **Icon rail** on the left: logo, queue, agent instructions, the light/dark button, the company's initials.
- **The queue beside the open invoice**: on the invoice and agent screens, a list of the queue stays on the left, grouped by status, so a clerk moves from one invoice to the next without going back.
- **The agent's run as a console**: one line per step with its time: what the model says, each tool call in mono (`get_invoice(invoice_id="INV-0435")`) and its result.
- **Fonts**: Instrument Sans (400, 500, 600) for the interface, JetBrains Mono (400, 500) for figures, ids and tool calls. Both load from Google Fonts.

## Light and dark

- `styles.css` holds the light tokens on `.app` and the dark ones on `.app[data-theme="dark"]`. Nothing else changes between modes.
- Every screen has a sun/moon button (`data-theme-toggle`). The small script at the end of each page sets the mode from the saved choice (`localStorage`, key `threeway-theme`), else from the system setting, and remembers the switch.
- In React: keep `data-theme` on the root element in state and drop the script.

### Main tokens

| Token | Light | Dark | Use |
|---|---|---|---|
| `--bg` | `#f3f4f2` | `#0e1318` | Page background |
| `--panel` | `#ffffff` | `#131a21` | Panels and boxes |
| `--raised` | `#eef1ef` | `#19212a` | Raised surfaces |
| `--line` | `#e1e5e3` | `#25303b` | Hairlines |
| `--text` | `#15201d` | `#e4e9ee` | Main text |
| `--text-2` | `#35423e` | `#c0c9d2` | Secondary text |
| `--muted` | `#5e6a66` | `#8e9aa8` | Labels, hints |
| `--accent` | `#177564` | `#6fc7b8` | Links, primary buttons, focus |
| `--waiting` | `#5e6a66` | `#a3aebb` | Status: waiting |
| `--progress` | `#2d5dc2` | `#86adff` | Status: in progress |
| `--signoff` | `#a3520f` | `#f2a65a` | Status: waiting for sign-off |
| `--decided` | `#35423e` | `#d0d7de` | Status: decided |
| `--approve` | `#1d7642` | `#74d39c` | Decision: approve, payment bar |
| `--reject` | `#b0342d` | `#f28b85` | Decision: reject, error state |
| `--hold` | `#82600c` | `#e8c35e` | Decision: hold |

Each status and decision colour has a matching `-bg` token for its chip background. `styles.css` also has `--skeleton` and `--skeleton-shine` for the loading state and `--paid-line` for the payment bar. The invoice PDF page keeps fixed paper colours in both modes.

## Three sizes

- **Large screen, 1520 px and up:** queue column 340 px, everything side by side.
- **Laptop, 1180–1519 px (13-inch screens):** queue column 280 px, collapsible to a 64 px strip of status dots (`data-queue="collapsed"` on `.app`).
- **Tablet, 768–1179 px:** the queue is a drawer over the page, opened by the Queue button (`data-queue="drawer-open"`); Escape or a tap outside closes it.
- Inside the main pane, a container query stacks the three-way match above the PDF whenever the pane is under 1000 px wide, so collapsing the queue on a laptop gives the side-by-side view back.
- No phone layout.

## Conventions

- Open any `.html` file in a browser. Fonts load from Google Fonts; everything else is local.
- Status classes: `st-waiting`, `st-progress`, `st-signoff`, `st-decided`. Decision classes: `dc-approve`, `dc-reject`, `dc-hold`. Every status and decision is shown with a word, never by colour alone.
- Live indicator: `.live`, with `live-off` (connecting), `live-idle` (agent idle) and `live-err` (updates paused).
- State pages: `.state-panel` (with `.is-error` for the error), skeletons with `.sk`.
- Icons are inline stroke SVGs (24 × 24, `currentColor`).
- Animations stop under `prefers-reduced-motion`.
- Data is fictional (Brévaux Industries SAS, Lyon, reference date 2 December 2026); the invoice PDF page is in French, the interface in English.
- Layouts are fluid: tables scroll sideways in their box, columns stack on narrower screens.
