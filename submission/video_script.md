# Demo Video Script — MSME Delayed-Payment Claim Desk (PakkaClaim)
**Target length:** ~2 min 45 sec (strictly ≤ 3:00)

---

### [0:00 – 0:25] Problem & User
- **Screen:** Title slide or `cases/C01/` 4 documents side-by-side (Udyam, PO, Invoice, Delivery Note — clearly marked `SAMPLE`).
- **Say:** *"Small suppliers in India are often paid late, and they can't quickly tell if their claim is valid, what proof is missing, or how much statutory interest is owed — because eligibility, dates, amounts, and delivery proof sit across four separate documents. We built PakkaClaim in BharatGen Playground with zero code: Patram 1.5 reads all four documents, and deterministic rules decide."*

### [0:25 – 0:55] Workflow Architecture
- **Screen:** Open `PakkaClaim_v6_hints` in Playground Graph view (4 documents → 4 Extract blocks → `R1–R4` Check blocks → `CALC_1–CALC_4` → Decision).
- **Say:** *"Patram 1.5 only extracts 20 fields and leaves absent or unreadable values empty. It never decides eligibility or calculates money. Four chained Check blocks enforce first-match-wins rules — missing proof, non-eligible suppliers, mismatches with a ₹1 tolerance, and human-review triggers — and four chained calculation blocks compute compounded interest using exact RBI bank rates: 17.25% up to 3 December 2026 and 18.75% from 4 December onward. Each run costs just 20 credits — all Check blocks are free."*

### [0:55 – 1:30] Live/Saved Walkthrough — `C01` (`READY_TO_CLAIM`) & `C05` (Hindi Phone Photo)
- **Screen:** Show `C01` result (`approve`, 48/48 checks passed, figures panel showing `30` credit days, `58` days overdue, `1,437.50` Month 1, `143.82` Dec 1–3, `1,302.71` Dec 4–28, **`2,884.03`** total). Then briefly flash `C05_delivery_note.jpg` (tilted Hindi phone photo with `हाँ` and `कोई आपत्ति नहीं`) and its `approve` / `₹2,884.03` output.
- **Say:** *"On our check example C01, every rule passes and PakkaClaim computes exact interest: ₹1,437.50 for November, ₹143.82 for 1–3 December at 17.25%, and ₹1,302.71 for 4–28 December at 18.75% — ₹2,884.03 total. On C05, a tilted smartphone photo of a bilingual Hindi-English challan with no English 'None' hint, Patram 1.5 reads 'हाँ' and 'कोई आपत्ति नहीं' cleanly and still returns the exact same ₹2,884.03."*

### [1:30 – 2:00] Catching Every Non-Ready Case (`C08`, `C11`, `C15`, `C16`)
- **Screen:** Quick cuts showing the failing rule banner on:
  - `C08` (`reject` — registered 7 days after invoice → `NOT_ELIGIBLE`)
  - `C11` (`refer` — delivery date missing → `FIX_DOCUMENTS`)
  - `C15` (`refer` — ₹5,000 PO vs invoice gap → `FIX_DOCUMENTS`)
  - `C16` (`refer` — *"3 shafts damaged on arrival"* → `HUMAN_REVIEW`)
- **Say:** *"Every non-ready case stops with a specific rule and reason: C08 is rejected because Udyam registration was 7 days after the invoice. C11 flags a missing delivery date instead of guessing. C15 catches a ₹5,000 PO-to-invoice mismatch. And C16 routes a damaged-goods objection to human review."*

### [2:00 – 2:30] Evaluation, Honest Failures & Reproducibility
- **Screen:** Show results table (`20/20` decisions, `0` wrong `READY_TO_CLAIM`, `400/400` fields, `5/5` exact `₹0.00`-diff interest, **plus** Run 1 failure callout: 1/7 → 20/20 after fixing 3 generic hints + baseline comparison + clean re-import check).
- **Say:** *"We locked expected.csv before scoring 20 synthetic SAMPLE cases. On Run 1, we caught an Indian-comma 10× read error and 'None'-to-null drift — with zero wrong READY_TO_CLAIM results because our fail-safe rules caught every error. After tightening just three generic hints, v6 hit 20/20 decisions, 0 wrong READY results, 400/400 fields, and 5/5 exact interest calculations — and a fresh re-import matched 3/3 identically across every rule and figure. By contrast, a single Patram Chat prompt on 8 balanced cases got 96.2% field accuracy yet only 4/8 decisions, 3 wrong READY results — including approving a Medium enterprise and a missing delivery date — and 0/4 interest calculations."*

### [2:30 – 2:45] Closing & Next Steps
- **Screen:** Summary slide (limits + scaling roadmap).
- **Say:** *"Next, we'll add a live RBI rate-history table, multi-invoice batching, more Indian languages, and part-payment schedules. PakkaClaim is ready to import and reproduce — thank you!"*
