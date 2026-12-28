"""Generate synthetic SAMPLE test cases C02-C20 and lock expected.csv.

Leaves cases/C01/ untouched (already generated and verified).
Every document is visibly marked SAMPLE with zero real personal/PAN/Aadhaar/bank data.
"""
import calendar
import csv
import math
import os
import random
from datetime import date, timedelta
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = r"c:\Users\nanda\OneDrive\Desktop\Projects\PakkaClaim"
CASES_DIR = os.path.join(ROOT, "cases")
EXPECTED_CSV = os.path.join(ROOT, "expected.csv")

W, H = 1240, 1754
FONT_REG = r"C:\Windows\Fonts\segoeui.ttf"
FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_SIG = r"C:\Windows\Fonts\segoepr.ttf"
FONT_SERIF = r"C:\Windows\Fonts\georgia.ttf"
FONT_SERIF_B = r"C:\Windows\Fonts\georgiab.ttf"
FONT_HI = r"C:\Windows\Fonts\Nirmala.ttc"

AS_OF = date(2026, 12, 28)
CUTOFF = date(2026, 12, 4)
MIN_DUE = date(2026, 10, 7)
R1 = 0.1725
R2 = 0.1875


def f_reg(s): return ImageFont.truetype(FONT_REG, s)
def f_bold(s): return ImageFont.truetype(FONT_BOLD, s)
def f_sig(s): return ImageFont.truetype(FONT_SIG, s)
def f_ser(s): return ImageFont.truetype(FONT_SERIF, s)
def f_serb(s): return ImageFont.truetype(FONT_SERIF_B, s)
def f_hi(s, bold=False):
    try:
        return ImageFont.truetype(FONT_HI, s, index=1 if bold else 0)
    except Exception:
        return ImageFont.truetype(FONT_HI, s)


def fmt_date(d: date | None) -> str:
    return "" if d is None else d.strftime("%d %b %Y")


def fmt_inr(v: float) -> str:
    neg = v < 0
    v = abs(v)
    whole = int(round(v * 100)) // 100
    paise = int(round(v * 100)) % 100
    s = str(whole)
    if len(s) > 3:
        last3 = s[-3:]
        rest = s[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        s = ",".join(groups) + "," + last3
    return ("-" if neg else "") + f"₹{s}.{paise:02d}"


def add_month_clamped(d: date) -> date:
    y, m = d.year, d.month + 1
    if m == 13:
        y, m = y + 1, 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def calc_interest(principal: float, due: date) -> dict:
    start = due + timedelta(days=1)
    if start > AS_OF:
        return {"days_overdue": 0, "m1": 0.0, "m2": 0.0, "rem_1725": 0.0, "rem_1875": 0.0, "total": 0.0}
    n_days = (AS_OF - start).days + 1
    bal = principal
    cur = start
    months = []
    while True:
        nxt = add_month_clamped(cur)
        if nxt <= AS_OF + timedelta(days=1):
            dim = (nxt - cur).days
            d1 = max(0, (min(nxt, CUTOFF) - cur).days)
            d2 = dim - d1
            mi = bal * ((R1 / 12.0) * (d1 / dim) + (R2 / 12.0) * (d2 / dim))
            months.append(mi)
            bal += mi
            cur = nxt
        else:
            break
    rem_end = AS_OF + timedelta(days=1)
    rd = (rem_end - cur).days
    rd1 = max(0, (min(rem_end, CUTOFF) - cur).days)
    rd2 = rd - rd1
    ri1 = bal * R1 * rd1 / 365.0
    ri2 = bal * R2 * rd2 / 365.0
    m1 = months[0] if len(months) >= 1 else 0.0
    m2 = months[1] if len(months) >= 2 else 0.0
    return {
        "days_overdue": n_days,
        "m1": round(m1, 2),
        "m2": round(m2, 2),
        "rem_1725": round(ri1, 2),
        "rem_1875": round(ri2, 2),
        "total": round(m1 + m2 + ri1 + ri2, 2),
    }


def add_watermark(img: Image.Image, alpha=26) -> Image.Image:
    overlay = Image.new("RGBA", img.size, (255, 255, 255, 0))
    od = ImageDraw.Draw(overlay)
    od.text((W // 2, H // 2), "SAMPLE", fill=(180, 40, 40, alpha), font=f_bold(150), anchor="mm")
    od.text((W // 2, H // 2 - 430), "SAMPLE", fill=(180, 40, 40, max(16, alpha - 6)), font=f_bold(110), anchor="mm")
    od.text((W // 2, H // 2 + 430), "SAMPLE", fill=(180, 40, 40, max(16, alpha - 6)), font=f_bold(110), anchor="mm")
    rotated = overlay.rotate(28, resample=Image.BICUBIC)
    return Image.alpha_composite(img.convert("RGBA"), rotated).convert("RGB")


def apply_phone_photo(img: Image.Image, seed: int) -> Image.Image:
    """Simulate a realistic handheld smartphone photo of a printed sheet."""
    rng = random.Random(seed)
    # Place on a subtle desk background
    desk = Image.new("RGB", (W + 140, H + 140), (204, 194, 178))
    # Subtle warm paper tint
    tint = Image.new("RGB", img.size, (252, 248, 236))
    paper = Image.blend(img, tint, 0.14)
    # Slight shadow behind paper
    shadow = Image.new("RGBA", desk.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rectangle([82, 84, 82 + W, 84 + H], fill=(40, 35, 28, 70))
    shadow = shadow.filter(ImageFilter.GaussianBlur(14))
    desk = Image.alpha_composite(desk.convert("RGBA"), shadow).convert("RGB")
    desk.paste(paper, (70, 70))
    # Small tilt
    angle = rng.choice([-2.4, -1.9, 1.8, 2.3])
    desk = desk.rotate(angle, resample=Image.BICUBIC, fillcolor=(196, 186, 170))
    # Uneven lighting gradient (brighter top-left, slightly dimmer bottom-right)
    grad = Image.new("L", desk.size, 255)
    gd = ImageDraw.Draw(grad)
    gw, gh = desk.size
    for y in range(0, gh, 4):
        shade = int(255 - 26 * (y / gh))
        gd.rectangle([0, y, gw, y + 4], fill=shade)
    r, g, b = desk.split()
    r = Image.eval(r, lambda x: x)
    # Apply subtle brightness ramp via multiply blend
    gimg = Image.merge("RGB", (grad, grad, grad))
    from PIL import ImageChops
    desk = ImageChops.multiply(desk, gimg)
    # Slight camera softness + tiny resize/crop back to crisp A4 size
    desk = desk.filter(ImageFilter.GaussianBlur(0.65))
    return desk.resize((W, H), resample=Image.BICUBIC)


def base_classic(accent_rgb, title, subtitle):
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([48, 48, W - 48, H - 48], outline=(210, 214, 220), width=3)
    d.rectangle([48, 48, W - 48, 102], fill=(254, 242, 242))
    d.line([48, 102, W - 48, 102], fill=(220, 38, 38), width=2)
    d.text((W // 2, 75), "SAMPLE  —  SYNTHETIC TEST DOCUMENT  (NOT A REAL RECORD)", fill=(185, 28, 28), font=f_bold(22), anchor="mm")
    d.rectangle([48, 102, W - 48, 256], fill=accent_rgb)
    d.text((92, 138), title, fill=(255, 255, 255), font=f_bold(42))
    d.text((92, 198), subtitle, fill=(235, 240, 250), font=f_reg(24))
    d.rounded_rectangle([W - 280, 140, W - 90, 214], radius=10, fill=(255, 255, 255))
    d.text((W - 185, 177), "SAMPLE", fill=accent_rgb, font=f_bold(24), anchor="mm")
    d.line([80, H - 115, W - 80, H - 115], fill=(220, 224, 230), width=2)
    d.text((W // 2, H - 82), "SAMPLE synthetic document created for Patram Innovision Hackathon testing.", fill=(120, 126, 136), font=f_reg(20), anchor="mm")
    return img, d


def base_alt(accent_rgb, title, subtitle):
    """Distinct alternative layout: left vertical accent bar, serif headers, clean white background."""
    img = Image.new("RGB", (W, H), (252, 252, 253))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 36, H], fill=accent_rgb)
    d.rectangle([36, 0, W, 56], fill=(254, 242, 242))
    d.text((W // 2 + 18, 28), "SAMPLE  |  SYNTHETIC TEST RECORD  |  NOT FOR REAL USE", fill=(185, 28, 28), font=f_bold(20), anchor="mm")
    d.text((96, 108), title, fill=(15, 23, 42), font=f_serb(46))
    d.text((96, 172), subtitle, fill=(71, 85, 105), font=f_ser(23))
    d.rectangle([W - 256, 106, W - 76, 166], fill=accent_rgb)
    d.text((W - 166, 136), "SAMPLE", fill=(255, 255, 255), font=f_bold(22), anchor="mm")
    d.line([96, 224, W - 76, 224], fill=accent_rgb, width=4)
    d.line([96, H - 105, W - 76, H - 105], fill=(203, 213, 225), width=2)
    d.text((96, H - 72), "Alternative layout — SAMPLE synthetic test set", fill=(100, 116, 139), font=f_ser(19))
    return img, d


def draw_kv(d, x, y, c1, c2, rh, rows, hbg=(241, 245, 249), htitle=None, alt=False):
    if htitle:
        d.rectangle([x, y, x + c1 + c2, y + 52], fill=hbg, outline=(190, 198, 210), width=2)
        d.text((x + 20, y + 26), htitle, fill=(30, 41, 59), font=f_serb(22) if alt else f_bold(23), anchor="lm")
        y += 52
    for idx, (k, v, bv) in enumerate(rows):
        if alt:
            d.line([x, y + rh, x + c1 + c2, y + rh], fill=(203, 213, 225), width=2)
            d.text((x + 8, y + rh // 2), k, fill=(71, 85, 105), font=f_ser(22), anchor="lm")
            d.text((x + c1 + 16, y + rh // 2), v, fill=(15, 23, 42), font=f_serb(24) if bv else f_ser(23), anchor="lm")
        else:
            bg = (255, 255, 255) if idx % 2 == 0 else (249, 250, 251)
            d.rectangle([x, y, x + c1, y + rh], fill=bg, outline=(200, 206, 216), width=2)
            d.rectangle([x + c1, y, x + c1 + c2, y + rh], fill=bg, outline=(200, 206, 216), width=2)
            d.text((x + 22, y + rh // 2), k, fill=(71, 85, 105), font=f_bold(22), anchor="lm")
            d.text((x + c1 + 22, y + rh // 2), v, fill=(15, 23, 42), font=f_bold(24) if bv else f_reg(24), anchor="lm")
        y += rh
    return y


def render_udyam(c, path):
    alt = c["layout"] == "alt"
    if alt:
        img, d = base_alt((30, 41, 59), "Udyam Registration Summary", "MSME Enterprise Record (SAMPLE)")
        y = 280
        d.text((96, y), f"Certificate ID:  SAMPLE-UDYAM-{c['id']}-0001", fill=(30, 41, 59), font=f_serb(24))
        y += 62
        rows = [
            ("Registered Enterprise Name", c["udyam_supplier"], True),
            ("Registration Date", fmt_date(c["reg_date"]), True),
            ("Enterprise Category", c["enterprise_type"], True),
            ("Primary Activity", c["major_activity"], True),
            ("Constitution", "Private Limited Company", False),
            ("Plant Address", "Plot 12, Synthetic Industrial Area, Pune, MH", False),
        ]
        draw_kv(d, 96, y, 420, 640, 82, rows, alt=True)
    else:
        img, d = base_classic((30, 64, 138), "UDYAM REGISTRATION CERTIFICATE", "Ministry of Micro, Small and Medium Enterprises  (SAMPLE FORMAT)")
        y = 330
        d.text((92, y), "Udyam Registration Number:", fill=(71, 85, 105), font=f_bold(24))
        d.text((435, y), f"SAMPLE-UDYAM-{c['id']}-0001", fill=(30, 64, 138), font=f_bold(26))
        y += 70
        rows = [
            ("Name of Enterprise", c["udyam_supplier"], True),
            ("Type of Enterprise", c["enterprise_type"], True),
            ("Major Activity", c["major_activity"], True),
            ("Date of Udyam Registration", fmt_date(c["reg_date"]), True),
            ("Organisation Type", "Private Limited Company", False),
            ("Location of Plant / Unit", "Plot 12, Synthetic Industrial Area, Pune, Maharashtra", False),
            ("PAN / Aadhaar", "Not applicable (SAMPLE)", False),
        ]
        y = draw_kv(d, 92, y, 420, 636, 76, rows, htitle="Enterprise Registration Details")
        y += 55
        d.rounded_rectangle([92, y, W - 92, y + 150], radius=12, fill=(239, 246, 255), outline=(147, 197, 253), width=2)
        d.text((124, y + 36), "Classification Summary", fill=(30, 64, 138), font=f_bold(24))
        d.text((124, y + 86), f"Type: {c['enterprise_type']}   |   Major Activity: {c['major_activity']}   |   Registered: {c['reg_date'].isoformat()}", fill=(30, 41, 59), font=f_bold(21))
    img = add_watermark(img)
    if c.get("photo_doc") == "udyam":
        img = apply_phone_photo(img, seed=int(c["id"][1:]))
        img.save(path, "JPEG", quality=80)
    else:
        img.save(path, "PNG")


def render_po(c, path):
    alt = c["layout"] == "alt"
    terms_text = c["payment_terms"] if c["payment_terms"] == "Not agreed" else f"{c['payment_terms']} days"
    if alt:
        img, d = base_alt((79, 70, 229), "Order for Goods (PO)", f"Reference: {c['po_no_po']}  |  SAMPLE")
        y = 268
        # Compact horizontal strip
        strip = [("Order No.", c["po_no_po"]), ("Order Date", fmt_date(c["po_date"])), ("Credit Terms", terms_text), ("Order Value", fmt_inr(c["po_amount"]))]
        sw = 266
        for i, (k, v) in enumerate(strip):
            sx = 96 + i * sw
            d.rectangle([sx, y, sx + sw - 10, y + 92], fill=(238, 242, 255), outline=(165, 180, 252), width=2)
            d.text((sx + 16, y + 26), k, fill=(67, 56, 202), font=f_bold(18))
            d.text((sx + 16, y + 60), v, fill=(15, 23, 42), font=f_bold(22))
        y += 130
        rows = [
            ("Vendor (Supplier)", c["po_supplier"], True),
            ("Issued By (Buyer)", c["po_buyer"], True),
            ("Payment Terms", terms_text, True),
            ("Total PO Amount (incl. taxes)", fmt_inr(c["po_amount"]), True),
            ("Scope of Supply", "20 Shaft Assemblies + 10 CNC Bracket Sets", False),
        ]
        draw_kv(d, 96, y, 420, 640, 82, rows, alt=True)
        y += 470
        d.text((96, y), "Note: Quote order reference on tax bill and goods receipt.", fill=(71, 85, 105), font=f_ser(21))
    else:
        img, d = base_classic((15, 118, 110), "PURCHASE ORDER", "Issued by Buyer  —  Commercial Supply Order  (SAMPLE)")
        y = 310
        y = draw_kv(d, 92, y, 340, 716, 66, [
            ("PO Number", c["po_no_po"], True),
            ("PO Date", fmt_date(c["po_date"]), False),
            ("Payment Terms", terms_text, True),
            ("Currency", "INR (₹)", False),
        ], hbg=(240, 253, 250), htitle="Order Details")
        y += 42
        bw = 510
        d.rectangle([92, y, 92 + bw, y + 178], fill=(249, 250, 251), outline=(200, 206, 216), width=2)
        d.rectangle([92, y, 92 + bw, y + 48], fill=(240, 253, 250), outline=(200, 206, 216), width=2)
        d.text((116, y + 24), "BUYER (ISSUED BY)", fill=(15, 118, 110), font=f_bold(21), anchor="lm")
        d.text((116, y + 84), c["po_buyer"], fill=(15, 23, 42), font=f_bold(22))
        d.text((116, y + 124), "Unit 4, Sample Tech Park, Mumbai", fill=(71, 85, 105), font=f_reg(20))
        d.text((116, y + 150), "GSTIN: SAMPLE-BUYER-0001", fill=(100, 116, 139), font=f_reg(18))

        sx = W - 92 - bw
        d.rectangle([sx, y, sx + bw, y + 178], fill=(249, 250, 251), outline=(200, 206, 216), width=2)
        d.rectangle([sx, y, sx + bw, y + 48], fill=(240, 253, 250), outline=(200, 206, 216), width=2)
        d.text((sx + 24, y + 24), "SUPPLIER (VENDOR)", fill=(15, 118, 110), font=f_bold(21), anchor="lm")
        d.text((sx + 24, y + 84), c["po_supplier"], fill=(15, 23, 42), font=f_bold(22))
        d.text((sx + 24, y + 124), "Plot 12, Synthetic Industrial Area, Pune", fill=(71, 85, 105), font=f_reg(20))
        d.text((sx + 24, y + 150), f"Udyam: SAMPLE-UDYAM-{c['id']}-0001", fill=(100, 116, 139), font=f_reg(18))

        y += 226
        cols = [("Item", 110), ("Description", 456), ("Qty", 110), ("Rate (₹)", 180), ("Amount (₹)", 200)]
        cx = 92
        for lbl, cw in cols:
            d.rectangle([cx, y, cx + cw, y + 54], fill=(15, 118, 110), outline=(15, 118, 110), width=2)
            d.text((cx + 16, y + 27), lbl, fill=(255, 255, 255), font=f_bold(22), anchor="lm")
            cx += cw
        y += 54
        item1 = c["po_amount"] * 0.7
        item2 = c["po_amount"] - item1
        for idx, vals in enumerate([
            ("1", "Precision Machined Shaft Assemblies", "20", f"{item1/20:,.2f}", f"{item1:,.2f}"),
            ("2", "CNC Mounting Brackets (Set)", "10", f"{item2/10:,.2f}", f"{item2:,.2f}"),
        ]):
            cx = 92
            bg = (255, 255, 255) if idx % 2 == 0 else (249, 250, 251)
            for (_, cw), val in zip(cols, vals):
                d.rectangle([cx, y, cx + cw, y + 66], fill=bg, outline=(200, 206, 216), width=2)
                d.text((cx + 16, y + 33), val, fill=(15, 23, 42), font=f_reg(22), anchor="lm")
                cx += cw
            y += 66
        y += 22
        d.rectangle([W - 92 - 470, y, W - 92, y + 72], fill=(240, 253, 250), outline=(15, 118, 110), width=3)
        d.text((W - 92 - 446, y + 36), "Total PO Amount:", fill=(15, 23, 42), font=f_bold(24), anchor="lm")
        d.text((W - 116, y + 36), fmt_inr(c["po_amount"]), fill=(15, 118, 110), font=f_bold(28), anchor="rm")
        y += 116
        d.text((92, y), f"Payment Terms: {terms_text} from date of delivery. All amounts incl. taxes.", fill=(51, 65, 85), font=f_reg(22))
    img = add_watermark(img)
    img.save(path, "PNG")


def render_invoice(c, path):
    alt = c["layout"] == "alt"
    bal = c["inv_total"] - c["amount_paid"]
    if alt:
        img, d = base_alt((15, 76, 129), "Supplier Tax Bill", f"Bill No: {c['inv_no']}  |  SAMPLE")
        y = 268
        rows = [
            ("Invoice Number", c["inv_no"], True),
            ("Date of Invoice", fmt_date(c["inv_date"]), True),
            ("Against Order (PO)", c["inv_po"], True),
            ("Seller (Supplier)", c["inv_supplier"], True),
            ("Bill To (Buyer)", c["inv_buyer"], True),
            ("Total Invoice Amount", fmt_inr(c["inv_total"]), True),
            ("Amount Paid Till Date", fmt_inr(c["amount_paid"]), True),
            ("Net Balance Due", fmt_inr(bal), True),
        ]
        draw_kv(d, 96, y, 420, 640, 82, rows, alt=True)
        y += 720
        d.rectangle([96, y, W - 76, y + 84], fill=(241, 245, 249), outline=(15, 76, 129), width=2)
        d.text((120, y + 42), f"Summary: Invoice Total {fmt_inr(c['inv_total'])}  |  Paid {fmt_inr(c['amount_paid'])}  |  Balance {fmt_inr(bal)}", fill=(15, 76, 129), font=f_serb(21), anchor="lm")
    else:
        img, d = base_classic((21, 101, 68), "TAX INVOICE", "Original for Recipient  —  Goods Supplied  (SAMPLE)")
        y = 310
        y = draw_kv(d, 92, y, 340, 716, 64, [
            ("Invoice Number", c["inv_no"], True),
            ("Invoice Date", fmt_date(c["inv_date"]), True),
            ("PO Reference Number", c["inv_po"], True),
        ], hbg=(236, 253, 245), htitle="Invoice Metadata")
        y += 40
        bw = 510
        d.rectangle([92, y, 92 + bw, y + 170], fill=(249, 250, 251), outline=(200, 206, 216), width=2)
        d.rectangle([92, y, 92 + bw, y + 46], fill=(236, 253, 245), outline=(200, 206, 216), width=2)
        d.text((116, y + 23), "SUPPLIER (SELLER)", fill=(21, 101, 68), font=f_bold(21), anchor="lm")
        d.text((116, y + 80), c["inv_supplier"], fill=(15, 23, 42), font=f_bold(22))
        d.text((116, y + 118), "Plot 12, Synthetic Industrial Area, Pune", fill=(71, 85, 105), font=f_reg(20))
        d.text((116, y + 146), "GSTIN: SAMPLE-SUPPLIER-0001", fill=(100, 116, 139), font=f_reg(18))

        bx = W - 92 - bw
        d.rectangle([bx, y, bx + bw, y + 170], fill=(249, 250, 251), outline=(200, 206, 216), width=2)
        d.rectangle([bx, y, bx + bw, y + 46], fill=(236, 253, 245), outline=(200, 206, 216), width=2)
        d.text((bx + 24, y + 23), "BUYER (BILL TO)", fill=(21, 101, 68), font=f_bold(21), anchor="lm")
        d.text((bx + 24, y + 80), c["inv_buyer"], fill=(15, 23, 42), font=f_bold(22))
        d.text((bx + 24, y + 118), "Unit 4, Sample Tech Park, Mumbai", fill=(71, 85, 105), font=f_reg(20))
        d.text((bx + 24, y + 146), "GSTIN: SAMPLE-BUYER-0001", fill=(100, 116, 139), font=f_reg(18))

        y += 220
        cols = [("Sl.", 90), ("Description of Goods", 476), ("Qty", 110), ("Rate (₹)", 180), ("Amount (₹)", 200)]
        cx = 92
        for lbl, cw in cols:
            d.rectangle([cx, y, cx + cw, y + 54], fill=(21, 101, 68), outline=(21, 101, 68), width=2)
            d.text((cx + 16, y + 27), lbl, fill=(255, 255, 255), font=f_bold(22), anchor="lm")
            cx += cw
        y += 54
        item1 = c["inv_total"] * 0.7
        item2 = c["inv_total"] - item1
        for idx, vals in enumerate([
            ("1", "Precision Machined Shaft Assemblies", "20", f"{item1/20:,.2f}", f"{item1:,.2f}"),
            ("2", "CNC Mounting Brackets (Set)", "10", f"{item2/10:,.2f}", f"{item2:,.2f}"),
        ]):
            cx = 92
            bg = (255, 255, 255) if idx % 2 == 0 else (249, 250, 251)
            for (_, cw), val in zip(cols, vals):
                d.rectangle([cx, y, cx + cw, y + 66], fill=bg, outline=(200, 206, 216), width=2)
                d.text((cx + 16, y + 33), val, fill=(15, 23, 42), font=f_reg(22), anchor="lm")
                cx += cw
            y += 66
        y += 30
        tx = W - 92 - 500
        for idx, (lbl, val) in enumerate([
            ("Invoice Total", fmt_inr(c["inv_total"])),
            ("Amount Paid", fmt_inr(c["amount_paid"])),
            ("Balance Payable", fmt_inr(bal)),
        ]):
            bg = (236, 253, 245) if idx == 0 else (255, 255, 255)
            d.rectangle([tx, y, tx + 260, y + 64], fill=bg, outline=(21, 101, 68), width=2)
            d.rectangle([tx + 260, y, tx + 500, y + 64], fill=bg, outline=(21, 101, 68), width=2)
            d.text((tx + 20, y + 32), lbl, fill=(15, 23, 42), font=f_bold(23), anchor="lm")
            d.text((tx + 480, y + 32), val, fill=(21, 101, 68) if idx == 0 else (15, 23, 42), font=f_bold(24), anchor="rm")
            y += 64
        d.text((92, y - 90), "Bank Details: Not included (SAMPLE)", fill=(100, 116, 139), font=f_reg(20))
    img = add_watermark(img)
    img.save(path, "PNG")


def render_delivery(c, path):
    alt = c["layout"] == "alt"
    hindi = c.get("hindi_dn", False)
    if hindi:
        img, d = base_classic((161, 98, 7), "DELIVERY CHALLAN / डिलीवरी चालान", "Proof of Goods Received  (SAMPLE Bilingual)")
        y = 320
        rows = [
            ("Challan No. / चालान सं.", f"DN-{c['id']}", False),
            ("PO Number / पीओ नंबर", c["dn_po"], True),
            ("Delivery Date / डिलीवरी तिथि", fmt_date(c["delivery_date"]), True),
            ("Supplier / आपूर्तिकर्ता", c["po_supplier"], False),
            ("Buyer / खरीदार", c["po_buyer"], False),
        ]
        # Draw bilingual KV rows with Nirmala font
        x, c1, c2, rh = 92, 410, 646, 74
        d.rectangle([x, y, x + c1 + c2, y + 54], fill=(254, 252, 232), outline=(190, 198, 210), width=2)
        d.text((x + 22, y + 27), "Delivery Details / डिलीवरी विवरण", fill=(30, 41, 59), font=f_hi(24, True), anchor="lm")
        y += 54
        for idx, (k, v, bv) in enumerate(rows):
            bg = (255, 255, 255) if idx % 2 == 0 else (249, 250, 251)
            d.rectangle([x, y, x + c1, y + rh], fill=bg, outline=(200, 206, 216), width=2)
            d.rectangle([x + c1, y, x + c1 + c2, y + rh], fill=bg, outline=(200, 206, 216), width=2)
            d.text((x + 20, y + rh // 2), k, fill=(71, 85, 105), font=f_hi(22, True), anchor="lm")
            d.text((x + c1 + 22, y + rh // 2), v, fill=(15, 23, 42), font=f_hi(24, bv), anchor="lm")
            y += rh
        y += 45
        d.rectangle([92, y, W - 92, y + 135], fill=(255, 251, 235), outline=(217, 119, 6), width=2)
        d.text((120, y + 38), "Written Objection / लिखित आपत्ति:", fill=(120, 53, 15), font=f_hi(24, True))
        d.text((120, y + 90), "कोई आपत्ति नहीं (None)", fill=(15, 23, 42), font=f_hi(30, True))
        y += 180
        d.rectangle([92, y, W - 92, y + 220], fill=(249, 250, 251), outline=(148, 163, 184), width=2)
        d.text((120, y + 36), "Receiver Confirmation / प्राप्तकर्ता हस्ताक्षर", fill=(30, 41, 59), font=f_hi(24, True))
        d.text((120, y + 94), "हस्ताक्षरित (Signed):", fill=(71, 85, 105), font=f_hi(24, True))
        d.text((380, y + 94), "हाँ", fill=(22, 101, 52), font=f_hi(30, True))
        d.text((120, y + 148), "Received By: R. Deshmukh (SAMPLE)", fill=(51, 65, 85), font=f_reg(22))
        d.line([W - 440, y + 150, W - 140, y + 150], fill=(100, 116, 139), width=2)
        d.text((W - 290, y + 114), "R. Deshmukh", fill=(30, 58, 138), font=f_sig(34), anchor="mm")
        d.text((W - 290, y + 176), "Signature / हस्ताक्षर", fill=(100, 116, 139), font=f_hi(19))
        img = add_watermark(img, alpha=22)
        img = apply_phone_photo(img, seed=int(c["id"][1:]))
        img.save(path, "JPEG", quality=80)
        return

    if alt:
        img, d = base_alt((180, 83, 9), "Goods Receipt Note", f"Receipt: GRN-{c['id']}  |  SAMPLE")
        y = 280
        rows = [
            ("PO Reference", c["dn_po"], True),
            ("Date Goods Delivered", fmt_date(c["delivery_date"]) if c["delivery_date"] else "", True),
            ("Receiver Signed", "Yes" if c["signed"] else "No", True),
            ("Written Objection", c["objection"], True),
            ("Supplier", c["po_supplier"], False),
            ("Buyer", c["po_buyer"], False),
        ]
        draw_kv(d, 96, y, 420, 640, 84, rows, alt=True)
        y += 560
        if c["signed"]:
            d.text((W - 280, y + 36), "R. Deshmukh", fill=(30, 58, 138), font=f_sig(36), anchor="mm")
        d.line([W - 440, y + 72, W - 120, y + 72], fill=(100, 116, 139), width=2)
        d.text((W - 280, y + 98), "Receiver Signature (SAMPLE)", fill=(100, 116, 139), font=f_ser(19), anchor="mm")
    else:
        img, d = base_classic((161, 98, 7), "DELIVERY NOTE / CHALLAN", "Proof of Goods Delivered & Received  (SAMPLE)")
        y = 315
        rows = [
            ("Delivery Note Number", f"DN-{c['id']}", False),
            ("PO Number", c["dn_po"], True),
            ("Delivery Date", fmt_date(c["delivery_date"]) if c["delivery_date"] else "", True),
            ("Supplier Name", c["po_supplier"], False),
            ("Buyer Name", c["po_buyer"], False),
        ]
        y = draw_kv(d, 92, y, 360, 696, 68, rows, hbg=(254, 252, 232), htitle="Delivery Details")
        y += 45
        cols = [("Sl.", 90), ("Item Description", 636), ("Quantity Delivered", 330)]
        cx = 92
        for lbl, cw in cols:
            d.rectangle([cx, y, cx + cw, y + 54], fill=(161, 98, 7), outline=(161, 98, 7), width=2)
            d.text((cx + 18, y + 27), lbl, fill=(255, 255, 255), font=f_bold(22), anchor="lm")
            cx += cw
        y += 54
        for idx, vals in enumerate([("1", "Precision Machined Shaft Assemblies", "20 units"), ("2", "CNC Mounting Brackets (Set)", "10 sets")]):
            cx = 92
            bg = (255, 255, 255) if idx % 2 == 0 else (254, 252, 232)
            for (_, cw), val in zip(cols, vals):
                d.rectangle([cx, y, cx + cw, y + 68], fill=bg, outline=(200, 206, 216), width=2)
                d.text((cx + 18, y + 34), val, fill=(15, 23, 42), font=f_reg(22), anchor="lm")
                cx += cw
            y += 68
        y += 55
        d.rectangle([92, y, W - 92, y + 128], fill=(255, 251, 235), outline=(217, 119, 6), width=2)
        d.text((120, y + 32), "Written Objection / Discrepancy Remarks:", fill=(120, 53, 15), font=f_bold(23))
        d.text((120, y + 80), c["objection"], fill=(15, 23, 42), font=f_bold(25 if len(c["objection"]) < 35 else 21))
        y += 172
        d.rectangle([92, y, W - 92, y + 210], fill=(249, 250, 251), outline=(148, 163, 184), width=2)
        d.text((120, y + 34), "Receiver Acknowledgement & Signature", fill=(30, 41, 59), font=f_bold(24))
        d.text((120, y + 86), "Receiver Signed:", fill=(71, 85, 105), font=f_bold(22))
        d.text((330, y + 86), "Yes" if c["signed"] else "No", fill=(22, 101, 52) if c["signed"] else (185, 28, 28), font=f_bold(26))
        d.text((120, y + 132), "Received By: R. Deshmukh (SAMPLE)" if c["signed"] else "Received By: (Unsigned)", fill=(51, 65, 85), font=f_reg(21))
        d.text((120, y + 168), f"Date: {fmt_date(c['delivery_date'])}" if c["delivery_date"] else "Date:", fill=(51, 65, 85), font=f_reg(21))
        d.line([W - 440, y + 148, W - 140, y + 148], fill=(100, 116, 139), width=2)
        if c["signed"]:
            d.text((W - 290, y + 114), "R. Deshmukh", fill=(30, 58, 138), font=f_sig(34), anchor="mm")
        else:
            d.text((W - 290, y + 114), "[UNSIGNED]", fill=(185, 28, 28), font=f_bold(20), anchor="mm")
        d.text((W - 290, y + 174), "Signature of Receiver (SAMPLE)", fill=(100, 116, 139), font=f_reg(18), anchor="mm")
    img = add_watermark(img)
    img.save(path, "PNG")


def base_case(cid: str, desc: str, expected: str, trigger: str, **overrides):
    c = {
        "id": cid,
        "desc": desc,
        "expected": expected,
        "trigger": trigger,
        "layout": "classic",
        "udyam_supplier": "Aarav Precision Components Pvt Ltd",
        "enterprise_type": "Micro",
        "major_activity": "Manufacturing",
        "reg_date": date(2024, 6, 15),
        "po_no_po": f"PO-2026-{cid[1:].zfill(4)}",
        "po_date": date(2026, 9, 15),
        "po_buyer": "Bharat Industrial Systems Ltd",
        "po_supplier": "Aarav Precision Components Pvt Ltd",
        "po_amount": 100000.0,
        "payment_terms": 30,
        "inv_no": f"INV-2026-{cid[1:].zfill(4)}",
        "inv_po": f"PO-2026-{cid[1:].zfill(4)}",
        "inv_buyer": "Bharat Industrial Systems Ltd",
        "inv_supplier": "Aarav Precision Components Pvt Ltd",
        "inv_date": date(2026, 9, 28),
        "inv_total": 100000.0,
        "amount_paid": 0.0,
        "dn_po": f"PO-2026-{cid[1:].zfill(4)}",
        "delivery_date": date(2026, 10, 1),
        "signed": True,
        "objection": "None",
        "hindi_dn": False,
        "photo_doc": None,
    }
    c.update(overrides)
    return c


CASES = [
    base_case("C01", "30-day terms (check example)", "READY_TO_CLAIM", "NONE"),
    base_case("C02", "Terms not agreed", "READY_TO_CLAIM", "NONE", payment_terms="Not agreed"),
    base_case("C03", "45-day terms, different layout", "READY_TO_CLAIM", "NONE", payment_terms=45, layout="alt"),
    base_case("C04", "60-day terms, capped to 45", "READY_TO_CLAIM", "NONE", payment_terms=60),
    base_case("C05", "Phone photo, Hindi-English delivery note", "READY_TO_CLAIM", "NONE", hindi_dn=True, photo_doc="delivery"),
    base_case("C06", "Medium enterprise", "NOT_ELIGIBLE", "R2: enterprise_type == Medium", enterprise_type="Medium"),
    base_case("C07", "Trader", "NOT_ELIGIBLE", "R2: major_activity == Trading", major_activity="Trading"),
    base_case("C08", "Registered after invoice", "NOT_ELIGIBLE", "R2: registration_date > invoice_date", reg_date=date(2026, 10, 5)),
    base_case("C09", "Medium, different layout", "NOT_ELIGIBLE", "R2: enterprise_type == Medium", enterprise_type="Medium", layout="alt"),
    base_case("C10", "Trader, phone photo", "NOT_ELIGIBLE", "R2: major_activity == Trading", major_activity="Trading", photo_doc="udyam"),
    base_case("C11", "Delivery date missing", "FIX_DOCUMENTS", "R1: delivery_date empty", delivery_date=None),
    base_case("C12", "Signature missing", "FIX_DOCUMENTS", "R1: receiver_signed == No", signed=False),
    base_case("C13", "Wrong PO number", "FIX_DOCUMENTS", "R3: po_number mismatch", dn_po="PO-2026-9999"),
    base_case("C14", "Wrong buyer", "FIX_DOCUMENTS", "R3: buyer_name mismatch", inv_buyer="Meridian Retail Corp"),
    base_case("C15", "Amount mismatch", "FIX_DOCUMENTS", "R3: |po_amount - invoice_total| > 1", inv_total=105000.0),
    base_case("C16", "Written objection", "HUMAN_REVIEW", "R4: written_objection != No objection", objection="3 shafts damaged on arrival; goods rejected"),
    base_case("C17", "Part payment", "HUMAN_REVIEW", "R4: amount_paid > 0 (part payment)", amount_paid=25000.0),
    base_case("C18", "Fully paid", "HUMAN_REVIEW", "R4: amount_paid >= invoice_total", amount_paid=100000.0),
    base_case("C19", "Not yet due", "HUMAN_REVIEW", "R4: due_date >= 2026-12-28", delivery_date=date(2026, 12, 5)),
    base_case("C20", "Due before 7 October 2026", "HUMAN_REVIEW", "R4: due_date < 2026-10-07", inv_date=date(2026, 8, 28), po_date=date(2026, 8, 20), delivery_date=date(2026, 9, 1)),
]


def main():
    rows = []
    for c in CASES:
        cid = c["id"]
        cdir = os.path.join(CASES_DIR, cid)
        os.makedirs(cdir, exist_ok=True)
        # Do NOT overwrite C01 (already generated & verified)
        if cid != "C01":
            u_ext = "jpg" if c.get("photo_doc") == "udyam" else "png"
            d_ext = "jpg" if c.get("hindi_dn") else "png"
            render_udyam(c, os.path.join(cdir, f"{cid}_udyam.{u_ext}"))
            render_po(c, os.path.join(cdir, f"{cid}_po.png"))
            render_invoice(c, os.path.join(cdir, f"{cid}_invoice.png"))
            render_delivery(c, os.path.join(cdir, f"{cid}_delivery_note.{d_ext}"))

        # Ground-truth calculation (exact calendar simulator)
        credit_days = 15 if c["payment_terms"] == "Not agreed" else min(int(c["payment_terms"]), 45)
        if c["delivery_date"] is not None:
            due = c["delivery_date"] + timedelta(days=credit_days)
            due_str = due.isoformat()
            calc = calc_interest(c["inv_total"], due) if c["expected"] == "READY_TO_CLAIM" else {
                "days_overdue": max(0, (AS_OF - due).days), "m1": "", "m2": "", "rem_1725": "", "rem_1875": "", "total": ""
            }
        else:
            due_str = ""
            calc = {"days_overdue": "", "m1": "", "m2": "", "rem_1725": "", "rem_1875": "", "total": ""}

        pg_status = {"READY_TO_CLAIM": "approve", "NOT_ELIGIBLE": "reject", "FIX_DOCUMENTS": "refer", "HUMAN_REVIEW": "refer"}[c["expected"]]
        rows.append({
            "case_id": cid,
            "description": c["desc"],
            "expected_decision": c["expected"],
            "expected_pg_status": pg_status,
            "trigger_rule": c["trigger"],
            "layout": c["layout"] + ("+photo" if c.get("photo_doc") else ""),
            "credit_days": credit_days,
            "delivery_date": c["delivery_date"].isoformat() if c["delivery_date"] else "",
            "due_date": due_str,
            "days_overdue": calc["days_overdue"],
            "invoice_total": int(c["inv_total"]),
            "amount_paid": int(c["amount_paid"]),
            "m1_interest": calc["m1"],
            "m2_interest": calc["m2"],
            "rem_int_1725": calc["rem_1725"],
            "rem_int_1875": calc["rem_1875"],
            "total_interest": calc["total"],
        })

    fieldnames = list(rows[0].keys())
    with open(EXPECTED_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    print(f"Generated C02-C20 (kept C01 untouched) and wrote {EXPECTED_CSV} ({len(rows)} cases).")
    for r in rows[:6]:
        print(f"  {r['case_id']}: {r['expected_decision']:14s} due={r['due_date']} N={r['days_overdue']} total={r['total_interest']}")


if __name__ == "__main__":
    main()
