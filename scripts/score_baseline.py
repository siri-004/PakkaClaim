"""Score baseline JSONs in results/baseline/Cxx.json against expected.csv."""
import csv
import json
import os

ROOT = r"c:\Users\nanda\OneDrive\Desktop\Projects\PakkaClaim"
EXP_CSV = os.path.join(ROOT, "expected.csv")
BASE_DIR = os.path.join(ROOT, "results", "baseline")
OUT_CSV = os.path.join(ROOT, "results", "scores_baseline.csv")
CASES = ["C01", "C02", "C04", "C05", "C06", "C11", "C15", "C16"]

with open(EXP_CSV, encoding="utf-8") as f:
    exp = {r["case_id"]: r for r in csv.DictReader(f)}

rows = []
dec_ok = wrong_ready = review_n = calc_ok = calc_tot = 0
for cid in CASES:
    d = json.load(open(os.path.join(BASE_DIR, f"{cid}.json"), encoding="utf-8"))
    e = exp[cid]
    got = d.get("decision", "")
    ok = got == e["expected_decision"]
    if ok:
        dec_ok += 1
    if got == "READY_TO_CLAIM" and e["expected_decision"] != "READY_TO_CLAIM":
        wrong_ready += 1
    if got == "HUMAN_REVIEW":
        review_n += 1
    ci = ""
    if e["total_interest"]:
        calc_tot += 1
        try:
            ci = abs(float(d.get("total_interest", -1)) - float(e["total_interest"])) <= 0.05
            if ci:
                calc_ok += 1
        except Exception:
            ci = False
    print(
        f"{cid}: exp={e['expected_decision']:14s} base={got:14s} ok={str(ok):5s} "
        f"exp_int={e['total_interest']:7s} base_int={d.get('total_interest')} "
        f"base_due={d.get('due_date')} base_cd={d.get('credit_days')}"
    )
    rows.append({
        "case_id": cid,
        "expected": e["expected_decision"],
        "baseline": got,
        "decision_ok": ok,
        "exp_interest": e["total_interest"],
        "base_interest": d.get("total_interest"),
        "calc_ok": ci,
        "base_due": d.get("due_date"),
        "base_credit_days": d.get("credit_days"),
        "base_reason": d.get("reason", ""),
    })

with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

print(
    f"\nBASELINE SUMMARY (8 balanced cases): decision={dec_ok}/8 ({100*dec_ok/8:.1f}%), "
    f"wrong_READY={wrong_ready}, HUMAN_REVIEW={review_n}/8, calc={calc_ok}/{calc_tot}"
)
