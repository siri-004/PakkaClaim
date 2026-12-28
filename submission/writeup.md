# MSME Delayed-Payment Claim Desk (PakkaClaim)
**Patram Innovision Hackathon — Track 1: Paperwork on Autopilot (BharatGen Playground, No-Code)**

## 1. Problem & User
Small Indian suppliers (micro and small enterprises) are frequently paid late and rarely know whether they can claim statutory delayed-payment interest, how much is owed, or which missing proof weakens a claim. **User:** owner or accountant of a micro or small enterprise. **Decision supported:** *is this unpaid invoice ready to claim?* **Root cause addressed:** eligibility, dates, party/amount matches, and delivery proof are scattered across four documents and checked manually.

## 2. Approach (No-Code BharatGen Playground Workflow)
Exported workflow: `workflow/PakkaClaim_v6_hints.json` (`version: 2`, 16 blocks, 48 deterministic rules, **20 credits/case** — 4 model steps × 5 credits; all Check blocks are free).

```
4 Documents → 4 Patram 1.5 Extract Blocks → R1–R4 Rule Blocks → CALC_1–CALC_4 Interest Engine → Decision
```

- **Patram 1.5 reads only:** extracts 20 structured fields across Udyam certificate (`supplier_name`, `enterprise_type`, `major_activity`, `registration_date`), Purchase Order (`po_number`, `buyer_name`, `supplier_name`, `po_amount`, `payment_terms`), Invoice (`invoice_number`, `po_number`, `buyer_name`, `supplier_name`, `invoice_date`, `invoice_total`, `amount_paid`), and Delivery Note (`po_number`, `delivery_date`, `receiver_signed`, `written_objection`). Absent or unreadable values are left empty (`null`). Clear Hindi terms (e.g., `हाँ` → `Yes`, `कोई आपत्ति नहीं` → `"No objection"`) are normalized; real objections stay verbatim.
- **Rules decide (first match wins):**
  1. `R1_FIX_DOCUMENTS` (22 rules): any required field empty, `receiver_signed` is No, or `amount_paid < 0`.
  2. `R2_NOT_ELIGIBLE` (3 rules): `Medium`, `Trading`, or `registration_date > invoice_date`.
  3. `R3_FIX_DOCUMENTS` (6 rules): supplier/buyer mismatch (`name_match`), PO mismatch (`same_as`), or `|po_amount − invoice_total| > ₹1`.
  4. `R4_HUMAN_REVIEW` (6 rules): unexpected `enterprise_type` / `major_activity`, written objection, `amount_paid > 0`, due date ≥ `2026-12-28`, or due date < `2026-10-07`.
  5. `READY_TO_CLAIM`: everything else.
- **Interest calculation (`CALC_1`–`CALC_4`):** as-of date fixed at **`2026-12-28`** for reproducibility; credit days capped at `45` (`15` if `"Not agreed"`); **3× RBI Bank Rate** verified on `rbi.org.in` — **17.25%/yr** (5.75%) up to `2026-12-03` and **18.75%/yr** (6.25%) from `2026-12-04`; monthly compounding anniversary-to-anniversary (month-end clamped, full months spanning `4 Dec` split by days); leftover days use `days/365` (**disclosed assumption**).
  - Because `pow()`, `**`, and `^` are unsupported in Playground formulas — and the eligible window (`2026-10-07`–`2026-12-27`) spans at most **82 days (≤ 2 full months)** — the workflow uses chained arithmetic blocks referencing Unix epoch days (`2026-12-28 = 20815`). Verified in Python across all 82 eligible dates (`max_diff < 1e-8`).
- **Platform mapping (disclosed limit):** Playground `Check` supports 3 top-level outcomes (`approve` / `refer` / `reject`). We map `READY_TO_CLAIM → approve`, `NOT_ELIGIBLE → reject`, and `FIX_DOCUMENTS` / `HUMAN_REVIEW → refer`, with `[R1..R4]` rule IDs/labels preserving the exact 4-way first-match-wins verdict and exact reason.

## 3. Evaluation Setup & Results
- **Test set (`cases/C01`–`C20`, 80 synthetic `SAMPLE` docs, no real personal/PAN/Aadhaar/bank data):** 5 `READY_TO_CLAIM`, 5 `NOT_ELIGIBLE`, 5 `FIX_DOCUMENTS`, 5 `HUMAN_REVIEW`. Includes alternative layouts (`C03`, `C09`), `60→45` day cap (`C04`), `"Not agreed"` (`C02`), tilted phone-photo Udyam (`C10`), and tilted bilingual Hindi-English phone-photo delivery challan (`C05`, rendered via Edge headless for accurate Devanagari shaping with no English `"None"` crutch).
- **Pre-committed ground truth:** [expected.csv](../expected.csv) was locked before any scored run.

| Metric | Run 1 (`v5`, `C01`–`C07` partial) | Final (`v6`, `C01`–`C20`) | Baseline (Patram Chat, 8 cases) |
|---|---|---|---|
| 4-way decision accuracy | 1/7 (14.3%) | **20/20 (100%)** | 4/8 (50.0%) |
| Playground 3-status accuracy | 3/7 (42.9%) | **20/20 (100%)** | N/A |
| **Wrong `READY_TO_CLAIM`** | **0** | **0** | **3** (`C06`, `C11`, `C15`) |
| Sent to `HUMAN_REVIEW` | 0/7 | 5/20 (25%, expected 5) | 0/8 (missed `C16`) |
| Field extraction accuracy | — | **400/400 (100%)\*** | 154/160 (96.2%) |
| Interest calc accuracy (`≤ ₹0.05`) | 1/5 | **5/5 (`₹0.00` diff)** | **0/4 (0.0%)** |

*\*`C03.payment_terms` extracted `"45 days"` (parsed natively as `45` inside `min()`); all other 399 fields matched exact normalized values. Baseline covered 8 balanced cases (`C01, C02, C04, C05, C06, C11, C15, C16`) stitched 2-up into 2 images to fit Chat's free-tier 2-page upload limit.*

**Why rules beat a single prompt:** Even at **96.2% field accuracy**, the single-prompt baseline got **only 50% decisions**, **0/4 interest calculations** (returning `0.0` on all 4 `READY` cases and `0.1438` on `C06`), and **3 dangerous wrong `READY_TO_CLAIM` results**:
- **`C06` (`Medium`):** extracted `"Medium"` correctly, yet still returned `READY_TO_CLAIM`.
- **`C11` (missing delivery date):** extracted `null` correctly, yet still returned `READY_TO_CLAIM` and invented `due_date: "2026-10-07"`.
- **`C15` (₹5,000 mismatch):** copied `₹1,05,000` into `po_amount` too, hiding the mismatch.
- **`C16` (damaged-goods objection):** missed the objection and hallucinated *"Micro, which is not Micro/Small/Medium"* → `NOT_ELIGIBLE`.

**Check-example verification (`C01`–`C05`):** `C01` (30d) **₹2,884.03** (`1,437.50 + 143.82 + 1,302.71`), `C02` (`"Not agreed"`→15d, 2-mo compound) **₹3,585.24**, `C03` (45d, alt layout) **₹2,165.24**, `C04` (60→45d) **₹2,165.24**, `C05` (Hindi phone photo) **₹2,884.03** — all exact to `₹0.00`.

**Clean re-import reproducibility check (`results/reimport/`):** Re-imported `workflow/PakkaClaim_v6_hints.json` in a fresh tab and re-ran `C01`, `C05`, and `C16` — **3/3 exact match** across top-level outcome, all 48 rule statuses, and all 16 computed figures (`₹2,884.03` on `C01` and `C05`; exact objection flag on `C16`).

## 4. Real Failures Found & Platform Discoveries (Preserved in `results/`)
1. **Run 1 (`results/full_v5_run1/`, kept untouched) caught 3 extraction issues — with 0 wrong `READY_TO_CLAIM`:**
   - `invoice_total` misread Indian-grouped `₹1,00,000.00` as `1000000` (10×) on `C02`–`C07` (absent `"Amount in words"`). Fixed via generic Indian-lakh digit-count hint in `v6`.
   - `written_objection` drifted to `"None"` on `C02`, `C04`, `C06`, `C07`; Playground coerces `"None"` to `null`, triggering `R1` before `R2`. Fixed via `"No objection"` hint explicitly forbidding `"None"`/`"Nil"`.
   - `payment_terms` `"Not agreed"` returned `null` on `C02`. Fixed via explicit non-null hint.
   - Notably, on Run 1's `C03`–`C05`, our interest engine still calculated exact 10× figures (`₹21,652.42`, `₹21,652.42`, `₹28,840.27`), confirming calculation determinism.
2. **Playground builder quirks documented:**
   - Random block IDs starting with digits (e.g. `74ywzss`) break formula lexing; renamed to letter-starting `f4deliv`.
   - Date literals like `28/12/2026` parse as division (`28÷12÷2026`), whereas date fields evaluate as exact Unix epoch days (`2026-12-28 = 20815`).
   - `name_match` uses fuzzy ≥85% similarity (could falsely match near-identical distinct company names).
   - Patram 1.5 Chat free tier limits uploads to **2 pages** (another reason the 4-document Workflow Studio is essential); for a fair baseline, each case's 4 original docs were stitched 2-up into 2 images (`results/baseline/inputs/`) with no text edits.

## 5. Limitations & Next Steps
- **Out of scope / current limits:** single invoice per run, fixed as-of date (`2026-12-28`), no rates before 7 Oct 2026, no part-payment interest schedules, `days/365` leftover-day assumption, and synthetic test layouts (held-out unseen real scans remain future validation).
- **Later scaling:** dynamic RBI rate-history table, multi-invoice batching per buyer, more Indian languages, part-payment interest schedules, demand-letter drafting, and accounting software integration.
