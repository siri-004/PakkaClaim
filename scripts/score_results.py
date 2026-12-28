"""Score exported Playground run JSONs in results/full/C01.json..C20.json against expected.csv.

Outputs console summary and writes results/scores_full.csv.
"""
import csv
import glob
import json
import os
import sys

ROOT = r"c:\Users\nanda\OneDrive\Desktop\Projects\PakkaClaim"
EXPECTED_CSV = os.path.join(ROOT, "expected.csv")
FULL_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "results", "full_v6")
OUT_CSV = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "results", "scores_v6.csv")

# Exact rule-ID prefix -> 4-way spec verdict (evaluated in exact first-match-wins order!)
RULE_ORDER = [
    ("r1f", "FIX_DOCUMENTS"),
    ("r2n", "NOT_ELIGIBLE"),
    ("r3m", "FIX_DOCUMENTS"),
    ("r4h", "HUMAN_REVIEW"),
]


def derive_decision(run_data: dict) -> tuple[str, str, str]:
    """Return (4-way spec verdict, pg_outcome_status, first_failed_rule_detail)."""
    dec = run_data.get("decision") or {}
    pg_status = (dec.get("outcome") or {}).get("status", "missing")
    rules = {r["id"]: r for r in dec.get("rules", [])}
    for r in dec.get("rules", []):
        rid = r.get("id", "")
        if r.get("status") != "pass":
            for prefix, verdict in RULE_ORDER:
                if rid.startswith(prefix):
                    return verdict, pg_status, f"{rid}: {r.get('detail', '')}"
    return "READY_TO_CLAIM", pg_status, ""


def get_block_facts(run_data: dict, block_id: str) -> dict:
    for b in run_data.get("blocks", []):
        if b.get("id") == block_id:
            return b.get("facts") or {}
    return {}


def main():
    with open(EXPECTED_CSV, encoding="utf-8") as f:
        expected = list(csv.DictReader(f))

    scored = []
    n_run = 0
    n_correct = 0
    n_pg_correct = 0
    n_wrong_ready = 0
    n_review = 0
    n_calc_expected = 0
    n_calc_ok = 0

    for row in expected:
        cid = row["case_id"]
        path = os.path.join(FULL_DIR, f"{cid}.json")
        if not os.path.exists(path):
            scored.append({
                "case_id": cid, "status": "NOT_RUN",
                "expected": row["expected_decision"], "actual": "",
                "decision_ok": "", "pg_expected": row["expected_pg_status"], "pg_actual": "",
                "exp_interest": row["total_interest"], "act_interest": "", "calc_ok": "",
                "reason": "",
            })
            continue

        n_run += 1
        with open(path, encoding="utf-8") as f:
            data = json.load(f)

        actual, pg_actual, reason = derive_decision(data)
        dec_ok = actual == row["expected_decision"]
        pg_ok = pg_actual == row["expected_pg_status"]
        if dec_ok:
            n_correct += 1
        if pg_ok:
            n_pg_correct += 1
        if actual == "READY_TO_CLAIM" and row["expected_decision"] != "READY_TO_CLAIM":
            n_wrong_ready += 1
        if actual == "HUMAN_REVIEW":
            n_review += 1

        c4 = get_block_facts(data, "calc4tt")
        act_int = c4.get("total_interest", "")
        exp_int = row["total_interest"]
        calc_ok = ""
        if exp_int != "":
            n_calc_expected += 1
            try:
                calc_ok = abs(float(act_int) - float(exp_int)) <= 0.05
                if calc_ok:
                    n_calc_ok += 1
            except Exception:
                calc_ok = False

        scored.append({
            "case_id": cid, "status": "RUN",
            "expected": row["expected_decision"], "actual": actual,
            "decision_ok": dec_ok, "pg_expected": row["expected_pg_status"], "pg_actual": pg_actual,
            "exp_interest": exp_int, "act_interest": round(float(act_int), 2) if act_int != "" and act_int is not None else "",
            "calc_ok": calc_ok, "reason": reason,
        })

    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(scored[0].keys()))
        w.writeheader()
        w.writerows(scored)

    print(f"Scored {n_run}/{len(expected)} cases -> {OUT_CSV}")
    print(f"  4-way decision accuracy : {n_correct}/{n_run}")
    print(f"  PG 3-status accuracy    : {n_pg_correct}/{n_run}")
    print(f"  Wrong READY_TO_CLAIM    : {n_wrong_ready}")
    print(f"  Sent to HUMAN_REVIEW    : {n_review}/{n_run}")
    print(f"  Calc accuracy (<=0.05)  : {n_calc_ok}/{n_calc_expected}")
    for s in scored:
        if s["status"] == "RUN" and (not s["decision_ok"] or s["calc_ok"] is False):
            print(f"  MISMATCH {s['case_id']}: exp={s['expected']} act={s['actual']} exp_int={s['exp_interest']} act_int={s['act_interest']} | {s['reason']}")


if __name__ == "__main__":
    main()
