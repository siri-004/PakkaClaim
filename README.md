# PakkaClaim

![Patram](https://img.shields.io/badge/Patram-1.5-blue?style=flat&labelColor=333333)
![BharatGen](https://img.shields.io/badge/BharatGen-Playground-orange?style=flat&labelColor=333333)
![Track](https://img.shields.io/badge/Track%201-Paperwork%20on%20Autopilot-008080?style=flat&labelColor=333333)
![No-Code](https://img.shields.io/badge/Workflow-100%25%20No--Code-2EA44F?style=flat&labelColor=333333)
![Test Cases](https://img.shields.io/badge/Test%20Cases-20%20Cases%20(80%20Docs)-2EA44F?style=flat&labelColor=333333)
![Documents](https://img.shields.io/badge/Documents-4%20Types-6F42C1?style=flat&labelColor=333333)
![Synthetic](https://img.shields.io/badge/Data-Synthetic%20SAMPLE-B91C1C?style=flat&labelColor=333333)

### MSME Delayed-Payment Claim Desk

**Patram 1.5 reads. Deterministic rules decide. Zero wrong `READY_TO_CLAIM` results.**

PakkaClaim is a no-code multi-document verification and statutory interest calculation workflow built for the **Patram Innovision Hackathon by BharatGen**, under **Track 1: Paperwork on Autopilot**.

> **Track 1 Compliance & Data Notice**
> - **100% no-code workflow:** The full claim-verification workflow (`workflow/PakkaClaim_v6_hints.json`) runs entirely inside the **BharatGen Playground** using **Patram 1.5** — no custom backend, API calls, or external code are needed to execute it.
> - **Helper scripts only:** Files under `scripts/` are offline helpers strictly for generating synthetic `SAMPLE` test documents, scoring exported Playground JSON results against `expected.csv`, and assembling the demo walkthrough video.
> - **Synthetic data only:** All 80 test documents in `cases/` are visibly marked **`SAMPLE`**. No real Aadhaar, PAN, GSTIN, bank account, or personal records are included.

### Demo Video
[![PakkaClaim Demo Video](https://img.youtube.com/vi/ijN3kBkkp7I/maxresdefault.jpg)](https://youtu.be/ijN3kBkkp7I)

Watch the 2:55 walkthrough: https://youtu.be/ijN3kBkkp7I

*(Also included directly in repo: [`submission/PakkaClaim_demo.mp4`](submission/PakkaClaim_demo.mp4) — 1080p, 4.78 MB, narrated walkthrough generated from real BharatGen Playground runs and exported JSON outputs.)*

---

## Problem Statement

Small suppliers in India (micro and small enterprises) are frequently paid late and often cannot tell whether they are eligible to claim statutory delayed-payment interest, how much is owed, or which proof is missing.

- **Target user:** Owner or accountant of a micro or small enterprise.
- **Decision supported:** *Is this unpaid invoice ready to claim?*
- **Root cause addressed:** Eligibility, dates, party/amount matches, and signed delivery proof are scattered across four separate documents and checked manually.

---

## Our Solution

**Patram 1.5** extracts 20 structured fields from four documents and leaves any absent or unreadable field empty (`null`). Deterministic Playground **`Check`** blocks evaluate first-match-wins rules and compute exact compounded interest — the model **only reads**, and rules **decide**.

### Supported Documents & Extracted Fields

| Document | Fields Extracted |
|---|---|
| **Udyam certificate** | `supplier_name`, `enterprise_type`, `major_activity`, `registration_date` |
| **Purchase order** | `po_number`, `buyer_name`, `supplier_name`, `po_amount`, `payment_terms` |
| **Invoice** | `invoice_number`, `po_number`, `buyer_name`, `supplier_name`, `invoice_date`, `invoice_total`, `amount_paid` |
| **Delivery note** | `po_number`, `delivery_date`, `receiver_signed`, `written_objection` |

**Normalization notes:**
- Absent, blank, or unreadable fields are returned empty (`null`) — never guessed.
- `payment_terms`: clear day counts (e.g., `"30 days"`, `"Net 30"`) normalize to integer days; `"Not agreed"` is preserved verbatim; unclear terms are left empty.
- Clear Hindi values are normalized to English (e.g., `हाँ` → `Yes`, `कोई आपत्ति नहीं` → `"No objection"`), while real objections stay verbatim.
- **Playground parser note:** the Playground coerces `"None"` to `null` in `facts`, so explicit printed `"None"` / `"Nil"` / `"कोई आपत्ति नहीं"` is extracted as `"No objection"` to keep `null` strictly for missing or unreadable fields.

---

## Decision Outcomes & Rules (First Match Wins)

| Verdict | Meaning | Playground `outcome.status` |
|---|---|---|
| **`READY_TO_CLAIM`** | All checks pass; claim and interest calculation are ready | `approve` |
| **`FIX_DOCUMENTS`** | Missing required field, unsigned delivery, negative paid amount, or cross-document mismatch | `refer` |
| **`HUMAN_REVIEW`** | Unexpected type/activity, written objection, any payment made, not yet due, or due before `2026-10-07` | `refer` |
| **`NOT_ELIGIBLE`** | `Medium` enterprise, `Trading` activity, or Udyam registration after invoice date | `reject` |

*Playground's `Check` block provides 3 top-level outcomes (`approve`, `refer`, `reject`). Each rule block and rule label is prefixed `[R1 FIX_DOCUMENTS]`, `[R2 NOT_ELIGIBLE]`, `[R3 FIX_DOCUMENTS]`, or `[R4 HUMAN_REVIEW]` so the first failing rule in `decision.rules[]` unambiguously gives the 4-way verdict and exact reason.*

### Rule Order
1. **`R1_FIX_DOCUMENTS` (22 rules):** any of the 20 required fields is empty, `receiver_signed` is No, or `amount_paid < 0`.
2. **`R2_NOT_ELIGIBLE` (3 rules):** `enterprise_type` is `Medium`, `major_activity` is `Trading`, or `registration_date` is after `invoice_date`.
3. **`R3_FIX_DOCUMENTS` (6 rules):** supplier names, buyer names, or PO numbers differ (`name_match` / `same_as`), or `|po_amount − invoice_total| > ₹1`.
4. **`R4_HUMAN_REVIEW` (6 rules):** `enterprise_type` not in `{Micro, Small, Medium}`, `major_activity` not in `{Manufacturing, Services, Trading}`, `written_objection` not `"No objection"`, `amount_paid > 0` (part/full/overpaid), due date on or after `2026-12-28`, or due date before `2026-10-07`.
5. **`READY_TO_CLAIM`:** everything else.

### Interest Calculation (`CALC_1`–`CALC_4`)
- **Fixed as-of date:** `2026-12-28` (for reproducibility).
- **Principal:** `invoice_total`.
- **Credit days:** agreed days capped at `45`; `15` if `"Not agreed"`.
- **Due date:** `delivery_date + credit days`. Interest starts the day after the due date.
- **Rate (3 × RBI Bank Rate, verified on `rbi.org.in`):**
  - **17.25%/yr** (5.75% Bank Rate) up to **3 Dec 2026**
  - **18.75%/yr** (6.25% Bank Rate) from **4 Dec 2026** onward
- **Compounding:** monthly, anniversary-to-anniversary starting the day after the due date (month-end clamped if that day does not exist); full months spanning 4 Dec split by `annual_rate / 12 × (days_at_rate / days_in_month)`.
- **Leftover days:** `days / 365` at each day's applicable rate *(disclosed assumption)*.
- **Check example (`C01`):** `₹1,00,000`, delivered `2026-10-01`, 30 days → due `2026-10-31` (58 days overdue). November: **₹1,437.50**; 1–3 Dec @ 17.25%: **₹143.82**; 4–28 Dec @ 18.75%: **₹1,302.71**; total interest: **₹2,884.03**.

*(Because Playground formulas do not support `pow()`, `**`, or `^` — and eligible due dates `2026-10-07` to `2026-12-27` span at most 82 days / ≤ 2 full months — interest is computed with exact closed-form chained arithmetic using Unix epoch days (`2026-12-28 = 20815`). Verified in Python across all 82 eligible dates with `max_diff < 1e-8`.)*

---

## Workflow Architecture

![PakkaClaim BharatGen Playground Graph Canvas](assets/workflow-graph.png)
*Actual BharatGen Playground graph canvas (4 Extract blocks feeding R1–R4 Check blocks into Decision; final `PakkaClaim_v6_hints.json` adds chained `CALC_1–CALC_4` interest blocks, totaling 16 blocks and 48 checks at **20 credits/case** — all Check blocks are free).*

```mermaid
flowchart LR
    D1["Udyam Certificate"] --> E1["Fields 1 (Extract)"]
    D2["Purchase Order"] --> E2["Fields 2 (Extract)"]
    D3["Invoice"] --> E3["Fields 3 (Extract)"]
    D4["Delivery Note"] --> E4["Fields 4 (Extract)"]
    E1 & E2 & E3 & E4 --> R1["R1_FIX_DOCUMENTS (22)"]
    E1 & E2 & E3 & E4 --> R2["R2_NOT_ELIGIBLE (3)"]
    E1 & E2 & E3 & E4 --> R3["R3_FIX_DOCUMENTS (6)"]
    E1 & E2 & E3 & E4 --> R4["R4_HUMAN_REVIEW (6)"]
    E1 & E2 & E3 & E4 --> C1["CALC_1_BASICS"] --> C2["CALC_2_MONTH1"] --> C3["CALC_3_MONTH2"] --> C4["CALC_4_TOTAL"]
    R1 & R2 & R3 & R4 & C4 --> DEC["Decision + Figures"]
```

---

## Evaluation Dataset (`cases/` & `expected.csv`)

**20 synthetic `SAMPLE` test cases** × 4 documents = **80 documents**, with ground truth locked in [`expected.csv`](expected.csv) **before** running scored tests.

| ID | Scenario | Expected Verdict | Expected Interest |
|---|---|---|---|
| `C01` | 30-day terms (check example) | `READY_TO_CLAIM` | `₹2,884.03` |
| `C02` | Payment terms `"Not agreed"` (15 days, 2-mo compound) | `READY_TO_CLAIM` | `₹3,585.24` |
| `C03` | 45-day terms, alternative layout | `READY_TO_CLAIM` | `₹2,165.24` |
| `C04` | 60-day terms, capped to 45 | `READY_TO_CLAIM` | `₹2,165.24` |
| `C05` | Tilted phone photo, Hindi-English delivery note (`हाँ`, `कोई आपत्ति नहीं`) | `READY_TO_CLAIM` | `₹2,884.03` |
| `C06` | Medium enterprise | `NOT_ELIGIBLE` | — |
| `C07` | Trader (`Trading`) | `NOT_ELIGIBLE` | — |
| `C08` | Registered after invoice date | `NOT_ELIGIBLE` | — |
| `C09` | Medium enterprise, alternative layout | `NOT_ELIGIBLE` | — |
| `C10` | Trader, tilted phone photo | `NOT_ELIGIBLE` | — |
| `C11` | Delivery date missing | `FIX_DOCUMENTS` | — |
| `C12` | Receiver signature missing (`No`) | `FIX_DOCUMENTS` | — |
| `C13` | Wrong PO number on delivery note | `FIX_DOCUMENTS` | — |
| `C14` | Wrong buyer name on invoice | `FIX_DOCUMENTS` | — |
| `C15` | PO vs invoice amount mismatch (`₹5,000`) | `FIX_DOCUMENTS` | — |
| `C16` | Written objection on delivery note | `HUMAN_REVIEW` | — |
| `C17` | Part payment (`₹25,000` paid) | `HUMAN_REVIEW` | — |
| `C18` | Fully paid (`₹1,00,000` paid) | `HUMAN_REVIEW` | — |
| `C19` | Not yet due (`2027-01-04`) | `HUMAN_REVIEW` | — |
| `C20` | Due before 7 October 2026 (`2026-10-01`) | `HUMAN_REVIEW` | — |

---

## Results

| Metric | Baseline (Patram Chat, 8 cases) | Run 1 (`v5`, `C01`–`C07`) | **Final `v6` (`C01`–`C20`)** |
|---|---|---|---|
| **4-way decision accuracy** | 4/8 (50.0%) | 1/7 (14.3%) | **20/20 (100.0%)** |
| **Playground 3-status accuracy** | N/A | 3/7 (42.9%) | **20/20 (100.0%)** |
| **Wrong `READY_TO_CLAIM` (worst error)** | **3** (`C06`, `C11`, `C15`) | **0** | **0** |
| **Sent to `HUMAN_REVIEW`** | 0/8 (missed `C16`) | 0/7 | **5/20** (exact match) |
| **Field extraction accuracy** | 154/160 (96.2%) | — | **400/400 (100.0%)\*** |
| **Interest calc accuracy (`≤ ₹0.05`)** | **0/4 (0.0%)** | 1/5 | **5/5 (`₹0.00` diff)** |
| **Clean re-import reproducibility** | N/A | — | **3/3 exact match** (`C01`, `C05`, `C16`) |

*\*`C03.payment_terms` extracted `"45 days"` (parsed natively as `45` inside `min()`); all other 399 fields matched exact normalized values. Baseline used 8 balanced cases (`C01, C02, C04, C05, C06, C11, C15, C16`) stitched 2-up into 2 images (`results/baseline/inputs/`) to fit Patram Chat's free-tier 2-page upload limit.*

### Why Rules Beat a Single Prompt
Even at **96.2% field accuracy**, the single-prompt baseline got only **4/8 decisions**, **0/4 interest calculations**, and **3 dangerous wrong `READY_TO_CLAIM` results**:
- **`C06` (`Medium`):** extracted `"Medium"` correctly, yet still returned `READY_TO_CLAIM`.
- **`C11` (missing date):** extracted `null` correctly, yet still returned `READY_TO_CLAIM` and invented `due_date: "2026-10-07"`.
- **`C15` (₹5,000 mismatch):** copied `₹1,05,000` into `po_amount` too, hiding the mismatch.
- **`C16` (objection):** missed the damaged-goods objection and rejected `Micro` as invalid.

### Honest Failures Preserved (`results/full_v5_run1/`) & Platform Findings
- **Run 1 caught 3 extraction issues (still 0 wrong `READY_TO_CLAIM`):** Indian comma `₹1,00,000.00` misread as `1000000` without `"Amount in words"`; `"None"` coerced to `null` in Playground `facts`; `"Not agreed"` returned `null`. Tightening just 3 generic field hints produced `v6` (`20/20`, zero rule/formula changes, zero test-doc edits).
- **Playground quirks discovered:** random block IDs starting with digits (e.g., `74ywzss`) break formula lexing (fixed via `f4deliv`); date literals like `28/12/2026` parse as division while date fields evaluate as exact Unix epoch days; `name_match` uses fuzzy ≥ 85% similarity; Chat free tier limits uploads to 2 pages.

---

## Repository Structure

```text
PakkaClaim/
├── README.md
├── .gitignore
├── expected.csv                  # Locked ground truth (20 cases)
├── assets/workflow-graph.png     # Real Playground canvas screenshot
├── workflow/                     # Exported Playground v2 JSONs (final: PakkaClaim_v6_hints.json)
├── cases/C01/ ... C20/           # 80 synthetic SAMPLE test documents
├── results/
│   ├── full_v6/                  # Final 20 raw Playground run JSONs
│   ├── full_v5_run1/             # Archived Run 1 failures (preserved)
│   ├── baseline/                 # 8 balanced Patram Chat outputs + 2-up stitched inputs
│   ├── reimport/                 # Clean re-import check (C01, C05, C16)
│   └── scores_*.csv              # Scored summaries
├── scripts/                      # Offline helper scripts only (not needed by workflow)
└── submission/                   # Write-up (≤ 2 pp), video script (≤ 3 min), checklist, demo MP4
```

---

## How to Reproduce

1. Open the **BharatGen Playground** Vision Studio (`https://playground.bharatgen.com/vision/studio/build`).
2. Click **`Import...`** and load **`workflow/PakkaClaim_v6_hints.json`**.
3. Upload the 4 documents from any case folder (e.g., `cases/C01/` or `cases/C05/` — note `C05` delivery note and `C10` Udyam are `.jpg`).
4. Click **`Run it live`** (20 credits) and compare the decision, trigger rule, and calculated figures against `expected.csv`.
5. *(Optional)* Score exported JSONs offline:
   ```bash
   python scripts/score_results.py results/full_v6 results/scores_v6.csv
   ```

---

## Out of Scope & Future Roadmap

- **Out of scope:** filing formal claims, legal advice, login/database/custom web app, bank rates before 7 Oct 2026, part-payment interest schedules, and real personal records.
- **Next steps:** dynamic RBI rate-history table, multi-invoice batching per buyer, more Indian languages and handwritten challans, part-payment schedules, demand-letter drafting, and accounting software integration (Tally / Zoho / GST).
