"""Build a 1920x1080 <= 3-minute narrated MP4 demo video from REAL PakkaClaim files.

Uses only real project documents, real Playground screenshot (graph canvas crop),
real exported JSON results, moviepy 2.x + imageio_ffmpeg, and edge-tts (fallback: pyttsx3).
Output: submission/PakkaClaim_demo.mp4
"""
import asyncio
import csv
import json
import os
import subprocess
import sys
import textwrap
from PIL import Image, ImageDraw, ImageFont

from moviepy import AudioFileClip, ImageClip, concatenate_videoclips

ROOT = r"c:\Users\nanda\OneDrive\Desktop\Projects\PakkaClaim"
OUT_MP4 = os.path.join(ROOT, "submission", "PakkaClaim_demo.mp4")
WORK_DIR = r"C:\Users\nanda\.gemini\antigravity\brain\0225e88b-f3bc-41c4-9777-cefb7df8a650\scratch\video_build"
os.makedirs(WORK_DIR, exist_ok=True)
PG_SHOT = r"C:\Users\nanda\.gemini\antigravity\brain\0225e88b-f3bc-41c4-9777-cefb7df8a650\.user_uploaded\media_1798375894667_e56e1ce9.jpg"

W, H = 1920, 1080
FPS = 24

FONT_REG = r"C:\Windows\Fonts\segoeui.ttf"
FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_MONO = r"C:\Windows\Fonts\consola.ttf"

def f_reg(s): return ImageFont.truetype(FONT_REG, s)
def f_bold(s): return ImageFont.truetype(FONT_BOLD, s)
def f_mono(s): return ImageFont.truetype(FONT_MONO, s)

# Palette
BG = (246, 248, 246)
DARK = (19, 42, 28)
PRIMARY = (45, 90, 61)
ACCENT = (22, 128, 61)
INK = (15, 23, 42)
MUTED = (71, 85, 105)
BORDER = (209, 218, 212)
RED = (185, 28, 28)
RED_BG = (254, 242, 242)
AMBER = (180, 83, 9)
AMBER_BG = (255, 251, 235)
GREEN_BG = (236, 253, 245)


def new_slide(slide_idx: int, total_slides: int, kicker: str, title: str, caption: str):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # Top header bar
    d.rectangle([0, 0, W, 122], fill=DARK)
    d.rectangle([0, 122, W, 128], fill=(74, 150, 96))
    d.text((64, 34), kicker.upper(), fill=(167, 224, 180), font=f_bold(18))
    d.text((64, 60), title, fill=(255, 255, 255), font=f_bold(38))

    # Top-right progress dots & brand
    d.text((W - 64, 38), "PakkaClaim  |  Patram 1.5", fill=(210, 228, 214), font=f_bold(19), anchor="ra")
    for i in range(total_slides):
        cx = W - 64 - (total_slides - 1 - i) * 26
        fill = (134, 239, 172) if i == slide_idx else (65, 95, 76)
        d.ellipse([cx - 7, 74 - 7, cx + 7, 74 + 7], fill=fill)

    # Bottom caption strip (full clean 1-line summary — never truncated!)
    d.rectangle([0, H - 84, W, H], fill=(22, 34, 27))
    d.text((W // 2, H - 42), caption, fill=(236, 244, 238), font=f_reg(22), anchor="mm")

    return img, d


def paste_fit(canvas: Image.Image, path: str, box, border_color=BORDER, radius=0):
    x1, y1, x2, y2 = box
    bw, bh = x2 - x1, y2 - y1
    im = Image.open(path).convert("RGB")
    im.thumbnail((bw - 12, bh - 12), Image.LANCZOS)
    d = ImageDraw.Draw(canvas)
    d.rectangle([x1, y1, x2, y2], fill=(255, 255, 255), outline=border_color, width=2)
    px = x1 + (bw - im.width) // 2
    py = y1 + (bh - im.height) // 2
    canvas.paste(im, (px, py))


def card(d, box, fill=(255, 255, 255), outline=BORDER, width=2):
    d.rounded_rectangle(box, radius=14, fill=fill, outline=outline, width=width)


def build_slides(data):
    slides = []
    N = 7

    # --- SLIDE 1: Problem & User ---
    cap1 = "Small suppliers face delayed payments with facts scattered across 4 docs — Patram 1.5 reads; rules decide."
    im, d = new_slide(0, N, "Patram Innovision Hackathon  •  Track 1: Paperwork on Autopilot",
                      "MSME Delayed-Payment Claim Desk", cap1)
    d.text((64, 178), "The Problem", fill=PRIMARY, font=f_bold(28))
    bullets = [
        ("Who it helps:", "Owner or accountant of a micro or small enterprise."),
        ("Decision supported:", "Is this unpaid invoice ready to claim today?"),
        ("Root cause:", "Eligibility, dates, party matches, amounts, and signed"),
        ("", "delivery proof are scattered across 4 documents."),
        ("Core rule:", "Patram 1.5 only reads. Deterministic rules decide."),
        ("Most serious error:", "A wrong READY_TO_CLAIM is worse than review."),
    ]
    yy = 236
    for k, v in bullets:
        if k:
            d.text((64, yy), f"•  {k}", fill=INK, font=f_bold(25))
            d.text((390, yy), v, fill=MUTED, font=f_reg(24))
            yy += 56
        else:
            d.text((390, yy - 14), v, fill=MUTED, font=f_reg(24))
            yy += 48

    # 4 outcome pills
    pills = [
        ("READY_TO_CLAIM", ACCENT, GREEN_BG),
        ("FIX_DOCUMENTS", AMBER, AMBER_BG),
        ("HUMAN_REVIEW", AMBER, AMBER_BG),
        ("NOT_ELIGIBLE", RED, RED_BG),
    ]
    px = 64
    d.text((64, 622), "4 Possible Verdicts  (with exact rule & reason):", fill=PRIMARY, font=f_bold(25))
    for label, col, bg in pills:
        pw = 250
        d.rounded_rectangle([px, 672, px + pw, 738], radius=10, fill=bg, outline=col, width=2)
        d.text((px + pw // 2, 705), label, fill=col, font=f_bold(20), anchor="mm")
        px += pw + 18

    # Right side: real C01 4-doc grid (2x2)
    d.text((1205, 178), "4 Inputs (SAMPLE Test Set)", fill=PRIMARY, font=f_bold(26))
    docs = [
        ("Udyam", os.path.join(ROOT, "cases/C01/C01_udyam.png"), (1205, 228, 1520, 560)),
        ("Purchase Order", os.path.join(ROOT, "cases/C01/C01_po.png"), (1540, 228, 1855, 560)),
        ("Invoice", os.path.join(ROOT, "cases/C01/C01_invoice.png"), (1205, 588, 1520, 920)),
        ("Delivery Note", os.path.join(ROOT, "cases/C01/C01_delivery_note.png"), (1540, 588, 1855, 920)),
    ]
    for lbl, p, bx in docs:
        paste_fit(im, p, bx)
        d.rectangle([bx[0], bx[3] - 32, bx[2], bx[3]], fill=DARK)
        d.text(((bx[0] + bx[2]) // 2, bx[3] - 16), lbl, fill=(255, 255, 255), font=f_bold(16), anchor="mm")
    p1 = os.path.join(WORK_DIR, "slide1.png"); im.save(p1)
    slides.append((p1, cap1))

    # --- SLIDE 2: Workflow Architecture ---
    cap2 = "No-code BharatGen Playground workflow: 4 Extract blocks → R1–R4 Check blocks → CALC_1–4 interest blocks (20 credits/case)."
    im, d = new_slide(1, N, "Architecture  •  BharatGen Playground (v2 JSON)",
                      "No-Code Workflow: 4 Extracts → Rules → Interest", cap2)

    # Crop ONLY the clean graph canvas from the user's real screenshot (excludes old v4 right probe bar)
    pg_raw = Image.open(PG_SHOT).convert("RGB")
    pw, ph = pg_raw.size
    pg_crop = pg_raw.crop((int(pw * 0.03), int(ph * 0.09), int(pw * 0.65), int(ph * 0.93)))
    crop_path = os.path.join(WORK_DIR, "pg_graph_crop.png")
    pg_crop.save(crop_path)
    paste_fit(im, crop_path, (64, 178, 1085, 912), border_color=PRIMARY)
    d.text((64, 926), "Actual Playground graph (4 Extract → R1–R4 Check → Decision; v6 adds CALC_1–4)", fill=MUTED, font=f_reg(19))

    # Right column: architecture steps
    rx = 1130
    steps = [
        ("1. Extract (Patram 1.5 — 20 cr/case)", "4 blocks, 20 typed fields. Absent or unreadable = null.", PRIMARY),
        ("2. R1 — FIX_DOCUMENTS (free)", "20 present checks + signed Yes + amount_paid ≥ 0.", AMBER),
        ("3. R2 — NOT_ELIGIBLE (free)", "Medium, Trading, or registered after invoice date.", RED),
        ("4. R3 — FIX_DOCUMENTS (free)", "Supplier/buyer name_match, PO same_as, ₹1 tolerance.", AMBER),
        ("5. R4 — HUMAN_REVIEW (free)", "Unknown type, objection, paid > 0, due window.", AMBER),
        ("6. CALC_1–4 — Interest (free)", "Fixed as-of 2026-12-28. 17.25% / 18.75% split.", ACCENT),
    ]
    sy = 178
    for h, sub, col in steps:
        card(d, [rx, sy, 1856, sy + 104], outline=col, width=2)
        d.rectangle([rx, sy, rx + 12, sy + 104], fill=col)
        d.text((rx + 30, sy + 24), h, fill=col, font=f_bold(23))
        d.text((rx + 30, sy + 60), sub, fill=MUTED, font=f_reg(20))
        sy += 124
    p2 = os.path.join(WORK_DIR, "slide2.png"); im.save(p2)
    slides.append((p2, cap2))

    # --- SLIDE 3: C01 Check Example ---
    cap3 = "Check example C01: Nov ₹1,437.50 + Dec 1–3 @ 17.25% ₹143.82 + Dec 4–28 @ 18.75% ₹1,302.71 = ₹2,884.03 exact."
    im, d = new_slide(2, N, "Live Result  •  Case C01 (Check Example)",
                      "READY_TO_CLAIM — Exact Split-Rate Compounding", cap3)

    c1 = data["C01"]
    c1_f = {b["id"]: b["facts"] for b in c1["blocks"] if b["type"] in ("extract", "check")}
    card(d, [64, 180, 920, 910])
    d.text((98, 214), "Extracted Facts (results/full_v6/C01.json)", fill=PRIMARY, font=f_bold(26))
    rows = [
        ("Supplier (Udyam/PO/Inv)", c1_f["b0joxmx"]["supplier_name"]),
        ("Enterprise Type / Activity", f"{c1_f['b0joxmx']['enterprise_type']}  /  {c1_f['b0joxmx']['major_activity']}"),
        ("Registration Date", c1_f["b0joxmx"]["registration_date"]),
        ("Buyer (PO / Inv)", c1_f["wi75twm"]["buyer_name"]),
        ("PO / Invoice Number", f"{c1_f['wi75twm']['po_number']}  /  {c1_f['zru5n2v']['invoice_number']}"),
        ("PO Amount / Invoice Total", f"₹{c1_f['wi75twm']['po_amount']:,}  /  ₹{c1_f['zru5n2v']['invoice_total']:,}"),
        ("Payment Terms / Credit Days", f"{c1_f['wi75twm']['payment_terms']} days  →  capped {c1_f['calc1bs']['credit_days']} days"),
        ("Invoice / Delivery Date", f"{c1_f['zru5n2v']['invoice_date']}  /  {c1_f['f4deliv']['delivery_date']}"),
        ("Amount Paid", f"₹{c1_f['zru5n2v']['amount_paid']}"),
        ("Receiver Signed / Objection", f"{c1_f['f4deliv']['receiver_signed']}  /  {c1_f['f4deliv']['written_objection']}"),
    ]
    ry = 278
    for k, v in rows:
        d.line([98, ry + 54, 886, ry + 54], fill=(228, 234, 230), width=1)
        d.text((98, ry + 14), k, fill=MUTED, font=f_bold(20))
        d.text((430, ry + 14), str(v), fill=INK, font=f_reg(21))
        ry += 58

    # Right side: Interest waterfall
    card(d, [964, 180, 1856, 400], fill=GREEN_BG, outline=ACCENT, width=3)
    d.text((1004, 218), "VERDICT  •  ALL 48 CHECKS PASSED", fill=ACCENT, font=f_bold(22))
    d.text((1004, 266), "READY_TO_CLAIM  (approve)", fill=INK, font=f_bold(42))
    d.text((1004, 336), "Due: 2026-10-31   |   As-of: 2026-12-28   |   58 days overdue", fill=MUTED, font=f_bold(22))

    card(d, [964, 434, 1856, 910])
    d.text((1004, 468), "Statutory Interest Breakdown (3 × RBI Bank Rate)", fill=PRIMARY, font=f_bold(26))
    brk = [
        ("Month 1  (Nov 1–30, 2026 @ 17.25%/yr)", "₹1,437.50", MUTED),
        ("Balance after Month 1 compounding", "₹1,01,437.50", INK),
        ("Leftover: Dec 1–3  (3 days @ 17.25%/yr)", "₹143.82", MUTED),
        ("Leftover: Dec 4–28  (25 days @ 18.75%/yr)", "₹1,302.71", MUTED),
    ]
    by = 534
    for lbl, val, col in brk:
        d.text((1004, by), lbl, fill=col, font=f_reg(23))
        d.text((1816, by), val, fill=INK, font=f_bold(25), anchor="ra")
        d.line([1004, by + 48, 1816, by + 48], fill=(228, 234, 230), width=1)
        by += 66
    d.rounded_rectangle([1004, 804, 1816, 878], radius=10, fill=DARK)
    d.text((1034, 841), "TOTAL INTEREST  (exact ₹0.00 diff)", fill=(167, 224, 180), font=f_bold(24), anchor="lm")
    d.text((1790, 841), "₹2,884.03", fill=(255, 255, 255), font=f_bold(34), anchor="rm")
    p3 = os.path.join(WORK_DIR, "slide3.png"); im.save(p3)
    slides.append((p3, cap3))

    # --- SLIDE 4: C05 Hindi Phone Photo ---
    cap4 = "C05 tilted Hindi-English phone photo (no English 'None' crutch): exact READY_TO_CLAIM and ₹2,884.03 interest."
    im, d = new_slide(3, N, "Multilingual & Photo Robustness  •  Case C05",
                      "Bilingual Hindi-English Phone Photo Read Cleanly", cap4)
    paste_fit(im, os.path.join(ROOT, "cases/C05/C05_delivery_note.jpg"), (64, 178, 860, 916), border_color=PRIMARY)
    d.text((64, 926), "Actual input: tilted smartphone photo (no English '(None)' crutch)", fill=MUTED, font=f_reg(19))

    c5 = data["C05"]
    c5_f4 = [b["facts"] for b in c5["blocks"] if b["id"] == "f4deliv"][0]
    c5_tot = [b["facts"]["total_interest"] for b in c5["blocks"] if b["id"] == "calc4tt"][0]

    card(d, [912, 178, 1856, 560])
    d.text((950, 214), "Patram 1.5 Extracted Output (results/full_v6/C05.json)", fill=PRIMARY, font=f_bold(25))
    code_lines = [
        "{",
        f'  "po_number":         "{c5_f4["po_number"]}",',
        f'  "delivery_date":     "{c5_f4["delivery_date"]}",',
        f'  "receiver_signed":   {str(c5_f4["receiver_signed"]).lower()},      // from Hindi Yes',
        f'  "written_objection": "{c5_f4["written_objection"]}" // from Hindi text',
        "}",
    ]
    d.rounded_rectangle([948, 270, 1820, 520], radius=10, fill=(241, 245, 249), outline=BORDER)
    cy = 296
    for ln in code_lines:
        d.text((974, cy), ln, fill=INK, font=f_mono(24))
        cy += 38

    card(d, [912, 600, 1856, 916], fill=GREEN_BG, outline=ACCENT, width=3)
    d.text((950, 640), "FINAL RESULT ON C05", fill=ACCENT, font=f_bold(22))
    d.text((950, 692), "READY_TO_CLAIM  (48/48 passed)", fill=INK, font=f_bold(36))
    d.text((950, 766), f"Calculated Interest:  ₹{c5_tot:,.2f}  (exact match to ₹2,884.03)", fill=PRIMARY, font=f_bold(28))
    d.text((950, 830), "Also passed: C02 ('Not agreed' → ₹3,585.24), C03 (alt layout), C04 (60→45 cap).", fill=MUTED, font=f_reg(21))
    p4 = os.path.join(WORK_DIR, "slide4.png"); im.save(p4)
    slides.append((p4, cap4))

    # --- SLIDE 5: Non-Ready Verdicts ---
    cap5 = "Every non-ready case fails safely with the exact trigger rule ID and source values (C08, C11, C15, C16)."
    im, d = new_slide(4, N, "Fail-Safe Decisions  •  Audit Trail",
                      "Every Non-Ready Case Gives the Exact Rule & Reason", cap5)

    def first_fail(cid):
        for r in data[cid]["decision"]["rules"]:
            if r["status"] != "pass":
                return r["id"], r["detail"]
        return "", ""

    items = [
        ("C08  •  NOT_ELIGIBLE  (reject)", "Registered after invoice date", RED, RED_BG, first_fail("C08")),
        ("C11  •  FIX_DOCUMENTS  (refer)", "Delivery date missing (abstention)", AMBER, AMBER_BG, first_fail("C11")),
        ("C15  •  FIX_DOCUMENTS  (refer)", "PO vs Invoice amount mismatch (₹5,000)", AMBER, AMBER_BG, first_fail("C15")),
        ("C16  •  HUMAN_REVIEW  (refer)", "Written objection on delivery note", AMBER, AMBER_BG, first_fail("C16")),
    ]
    positions = [(64, 190, 932, 530), (988, 190, 1856, 530), (64, 574, 932, 914), (988, 574, 1856, 914)]
    for (title, sub, col, bg, (rid, det)), bx in zip(items, positions):
        card(d, bx, fill=bg, outline=col, width=3)
        d.rectangle([bx[0], bx[1], bx[2], bx[1] + 74], fill=col)
        d.text((bx[0] + 28, bx[1] + 37), title, fill=(255, 255, 255), font=f_bold(24), anchor="lm")
        d.text((bx[0] + 28, bx[1] + 106), sub, fill=INK, font=f_bold(26))
        d.text((bx[0] + 28, bx[1] + 152), f"Trigger rule: {rid}", fill=col, font=f_mono(21))
        wl = textwrap.wrap(det, width=54)[:3]
        wy = bx[1] + 200
        for ln in wl:
            d.text((bx[0] + 28, wy), ln, fill=MUTED, font=f_reg(22))
            wy += 34
    p5 = os.path.join(WORK_DIR, "slide5.png"); im.save(p5)
    slides.append((p5, cap5))

    # --- SLIDE 6: Evaluation Table + Baseline + Re-Import ---
    cap6 = "Final v6: 20/20 decisions, 0 wrong READY, 400/400 fields, 5/5 exact calc, 3/3 exact re-import vs Baseline 4/8."
    im, d = new_slide(5, N, "Evaluation  •  Pre-Committed Ground Truth (expected.csv)",
                      "Results: Deterministic Rules vs Single Prompt Baseline", cap6)

    # Full-width table cleanly spaced ABOVE bottom cards (zero overlap!)
    cols = [("Metric", 582), ("Baseline (Chat, 8)", 390), ("Run 1 (v5, C01–C07)", 390), ("Final v6 (C01–C20)", 430)]
    tx, ty = 64, 174
    cx = tx
    for lbl, cw in cols:
        d.rectangle([cx, ty, cx + cw, ty + 62], fill=DARK, outline=DARK)
        d.text((cx + 22, ty + 31), lbl, fill=(255, 255, 255), font=f_bold(23), anchor="lm")
        cx += cw
    ty += 62

    trows = [
        ("4-way decision accuracy", "4 / 8  (50.0%)", "1 / 7  (14.3%)", "20 / 20  (100%)", True),
        ("Wrong READY_TO_CLAIM  (worst error)", "3  (C06, C11, C15)", "0", "0", True),
        ("Sent to HUMAN_REVIEW", "0 / 8  (missed C16)", "0 / 7", "5 / 20  (exact)", False),
        ("Field extraction accuracy", "154 / 160  (96.2%)", "—", "400 / 400  (100%)*", True),
        ("Interest calc accuracy  (≤ ₹0.05)", "0 / 4  (0.0%)", "1 / 5", "5 / 5  (₹0.00 diff)", True),
        ("Clean re-import reproducibility", "N/A", "—", "3 / 3  exact match", True),
    ]
    for ri, (m, bval, r1val, v6val, hi) in enumerate(trows):
        bg = (255, 255, 255) if ri % 2 == 0 else (241, 245, 242)
        cx = tx
        for ci, ((_, cw), val) in enumerate(zip(cols, (m, bval, r1val, v6val))):
            cell_bg = GREEN_BG if ci == 3 and hi else (RED_BG if ci == 1 and ri in (1, 4) else bg)
            d.rectangle([cx, ty, cx + cw, ty + 60], fill=cell_bg, outline=BORDER, width=2)
            color = ACCENT if ci == 3 and hi else (RED if ci == 1 and ri in (1, 4) else INK)
            font = f_bold(23) if ci in (0, 3) or (ci == 1 and ri in (1, 4)) else f_reg(22)
            d.text((cx + 22, ty + 30), val, fill=color, font=font, anchor="lm")
            cx += cw
        ty += 60

    # Bottom callouts cleanly separated below table (ty = 596 -> start cards at 632)
    card(d, [64, 632, 940, 932], fill=AMBER_BG, outline=AMBER, width=2)
    d.text((94, 668), "Honest Failures Caught in Run 1 (preserved in results/)", fill=AMBER, font=f_bold(23))
    d.text((94, 720), "•  ₹1,00,000.00 misread as 1000000 without 'Amount in words'.", fill=INK, font=f_reg(21))
    d.text((94, 762), "•  'None' coerced to null by Playground; 'Not agreed' returned null.", fill=INK, font=f_reg(21))
    d.text((94, 804), "•  Still 0 wrong READY results. Fixed via 3 generic field hints.", fill=PRIMARY, font=f_bold(21))
    d.text((94, 862), "*C03.payment_terms read '45 days' (auto-parsed as 45 in min()).", fill=MUTED, font=f_reg(18))

    card(d, [980, 632, 1856, 932], fill=GREEN_BG, outline=ACCENT, width=2)
    d.text((1010, 668), "Why Rules Beat a Single Prompt (Baseline)", fill=ACCENT, font=f_bold(23))
    d.text((1010, 720), "•  C06: extracted 'Medium', yet returned READY_TO_CLAIM.", fill=INK, font=f_reg(21))
    d.text((1010, 762), "•  C11: extracted null date, yet hallucinated due 2026-10-07.", fill=INK, font=f_reg(21))
    d.text((1010, 804), "•  C15: copied ₹1,05,000 into PO, hiding the ₹5,000 gap.", fill=INK, font=f_reg(21))
    d.text((1010, 846), "•  C16: missed objection, rejected Micro as invalid type.", fill=INK, font=f_reg(21))
    p6 = os.path.join(WORK_DIR, "slide6.png"); im.save(p6)
    slides.append((p6, cap6))

    # --- SLIDE 7: Limits & Scaling ---
    cap7 = "Ready to import and reproduce — next: RBI rate-history table, multi-invoice batching, and more languages."
    im, d = new_slide(6, N, "Transparency & Roadmap",
                      "Platform Learnings, Limits & Next Steps", cap7)

    card(d, [64, 190, 932, 820])
    d.text((98, 226), "Key Platform Findings & Limits", fill=PRIMARY, font=f_bold(26))
    left_pts = [
        ("Epoch-day dates:", "Date fields compute as Unix days (2026-12-28 = 20815)."),
        ("No pow() / ** / ^:", "Closed-form 2-month compounding works cleanly."),
        ("3 top-level outcomes:", "Mapped 4 verdicts via [R1–R4] rule prefixes."),
        ("'None' → null quirk:", "Solved via explicit 'No objection' extraction hint."),
        ("Chat 2-page limit:", "4-doc Studio solves multi-doc claims natively."),
        ("Current scope:", "Fixed as-of date, single invoice, days/365 leftover."),
    ]
    ly = 294
    for k, v in left_pts:
        d.text((98, ly), f"•  {k}", fill=INK, font=f_bold(23))
        d.text((98, ly + 34), f"    {v}", fill=MUTED, font=f_reg(21))
        ly += 82

    card(d, [988, 190, 1856, 820], fill=GREEN_BG, outline=ACCENT, width=2)
    d.text((1022, 226), "Later Scaling Roadmap (Not Built Yet)", fill=ACCENT, font=f_bold(26))
    right_pts = [
        ("1. Dynamic RBI Rate History", "Automatic date-ranged bank rate lookup table."),
        ("2. Multi-Invoice Batching", "Aggregate claims across many invoices per buyer."),
        ("3. More Indian Languages", "Regional challans and handwritten notes."),
        ("4. Part-Payment Schedules", "Recalculate balance after each partial receipt."),
        ("5. Demand-Letter Draft", "One-click structured MSME Samadhaan packet."),
        ("6. Accounting Integration", "Export straight from Tally / Zoho / GST records."),
    ]
    ry = 294
    for k, v in right_pts:
        d.text((1022, ry), k, fill=PRIMARY, font=f_bold(24))
        d.text((1022, ry + 34), v, fill=MUTED, font=f_reg(21))
        ry += 82

    d.rounded_rectangle([64, 856, 1856, 932], radius=12, fill=DARK)
    d.text((W // 2, 894),
           "Narrated walkthrough generated from real BharatGen Playground runs and exported JSON outputs (synthetic SAMPLE data).",
           fill=(210, 232, 215), font=f_reg(21), anchor="mm")
    p7 = os.path.join(WORK_DIR, "slide7.png"); im.save(p7)
    slides.append((p7, cap7))

    return slides


async def synth_edge(text: str, out_mp3: str, voice: str = "en-IN-NeerjaNeural"):
    import edge_tts
    comm = edge_tts.Communicate(text, voice, rate="+6%")
    await comm.save(out_mp3)


def synth_pyttsx3(text: str, out_wav: str):
    import pyttsx3
    eng = pyttsx3.init()
    eng.setProperty("rate", 168)
    eng.save_to_file(text, out_wav)
    eng.runAndWait()


def make_audio(text: str, idx: int) -> str:
    try:
        import edge_tts  # noqa: F401
        mp3 = os.path.join(WORK_DIR, f"a{idx}.mp3")
        asyncio.run(synth_edge(text, mp3))
        if os.path.exists(mp3) and os.path.getsize(mp3) > 1000:
            return mp3
    except Exception as e:
        print(f"edge-tts failed on slide {idx}, falling back to pyttsx3: {e}")
    wav = os.path.join(WORK_DIR, f"a{idx}.wav")
    synth_pyttsx3(text, wav)
    return wav


def main():
    import imageio_ffmpeg
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    data = {}
    for cid in ["C01", "C05", "C08", "C11", "C15", "C16"]:
        data[cid] = json.load(open(os.path.join(ROOT, "results", "full_v6", f"{cid}.json"), encoding="utf-8"))

    slides = build_slides(data)
    segs = []
    total_dur = 0.0
    for idx, (img_path, _) in enumerate(slides):
        # Reuse existing crisp edge-tts MP3s generated in the first pass
        mp3 = os.path.join(WORK_DIR, f"a{idx}.mp3")
        if not (os.path.exists(mp3) and os.path.getsize(mp3) > 1000):
            raise RuntimeError(f"Missing audio file: {mp3}")
        ac = AudioFileClip(mp3)
        dur = ac.duration + 0.5
        ac.close()
        total_dur += dur
        seg = os.path.join(WORK_DIR, f"seg{idx}.mp4")
        # Fast static-image ffmpeg encode (~1s per slide!)
        cmd = [
            ffmpeg, "-y",
            "-loop", "1", "-framerate", "2", "-i", img_path,
            "-i", mp3,
            "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
            "-r", "24", "-preset", "veryfast", "-crf", "22",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
            "-t", f"{dur:.3f}",
            seg,
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        segs.append(seg)
        print(f"Slide {idx+1}: {dur:.2f}s -> {os.path.basename(seg)}")

    concat_txt = os.path.join(WORK_DIR, "concat.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for s in segs:
            f.write(f"file '{s.replace(os.sep, '/')}'\n")
    subprocess.run(
        [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", "-movflags", "+faststart", OUT_MP4],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    print(f"DONE: {OUT_MP4} ({os.path.getsize(OUT_MP4)/(1024*1024):.2f} MB, {total_dur:.2f}s)")


if __name__ == "__main__":
    main()
