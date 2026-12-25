"""Printable test kit: QR labels for three dummy parcels and what to enter at each checkpoint."""
import io
import sys

import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from plan import NAMES, PARCELS, entries  # noqa: E402

INK = colors.HexColor("#172033")
TAPE = colors.HexColor("#F2B705")
SOFT = colors.HexColor("#4A5568")
RULE = colors.HexColor("#C5CED8")
BASE = "Helvetica"
H1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=INK, spaceAfter=6)
H2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=INK, spaceBefore=6, spaceAfter=4)
P = ParagraphStyle("p", fontName=BASE, fontSize=9.5, leading=13, textColor=INK, spaceAfter=4)
SMALL = ParagraphStyle("s", fontName=BASE, fontSize=8.2, leading=10.5, textColor=INK)
CELL = ParagraphStyle("c", fontName=BASE, fontSize=8.2, leading=10.2, textColor=INK)
CELLB = ParagraphStyle("cb", parent=CELL, fontName="Helvetica-Bold")


def qr(value, size=26 * mm):
    img = qrcode.make(value, box_size=10, border=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return Image(buf, width=size, height=size)


def label(value, what):
    t = Table([[qr(value)], [Paragraph(f"<b>{value}</b>", ParagraphStyle("l", parent=SMALL, alignment=1, fontSize=9))],
               [Paragraph(what, ParagraphStyle("w", parent=SMALL, alignment=1, textColor=SOFT, fontSize=7.4))]],
              colWidths=[40 * mm])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, INK), ("LINEABOVE", (0, 0), (-1, 0), 4, TAPE),
                           ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("TOPPADDING", (0, 0), (-1, -1), 2),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    return t


def grid(cells, cols=4):
    rows = [cells[i:i + cols] + [""] * (cols - len(cells[i:i + cols])) for i in range(0, len(cells), cols)]
    t = Table(rows, colWidths=[44 * mm] * cols, hAlign="LEFT")
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


def footer(c, doc):
    c.saveState()
    c.setFont(BASE, 7.5)
    c.setFillColor(SOFT)
    c.drawString(15 * mm, 10 * mm, "TriNetra-Link capture test kit  |  dummy parcels, test data only")
    c.drawRightString(195 * mm, 10 * mm, f"Page {doc.page}")
    c.restoreState()


story = []
story.append(Paragraph("TriNetra-Link capture test kit", H1))
story.append(Paragraph(
    "Three dummy parcels to check that the phone app, the capture server and the console work together. Print this "
    "file (or show the QR codes on a laptop screen and scan them from there). Cut out the labels of each parcel and "
    "stick them on a box: the box sticker on the lid, the item tag on whatever is inside, the flyer seal on the outer "
    "bag or wrapping. Keep the replacement labels (marked <b>tamper</b>) aside until the step that uses them.", P))
story.append(Paragraph("Before you start", H2))
story.append(Paragraph(
    "1. The capture server and the console are running on the laptop, and the phone reaches the app at "
    "<b>http://localhost:8000</b> (after <b>adb reverse tcp:8000 tcp:8000</b>). Token: <b>test123</b>.<br/>"
    "2. Weights: weigh the box on a kitchen scale three times, or type the three weights given in the tables. Scale ID "
    "<b>KITCHEN-1</b>, status <b>Manual</b>.<br/>"
    "3. Photos: at every checkpoint take TOP, FRONT and SEAL from the same spot. From CP2 on, line the box up with the "
    "faint CP1 photo the app shows. A different angle can be read as a change to the box.<br/>"
    "4. Use the <b>Scan</b> buttons for the journey code, box seal QR, serial number and the layered seals. Leave "
    "fields not listed for a checkpoint empty (for example the return flyer before CP4).<br/>"
    "5. After CP5, refresh the console at <b>http://127.0.0.1:8600</b>, find the journey under \"Your captures\" "
    "and press <b>Analyze</b>.", P))
summary = [[Paragraph("<b>Parcel</b>", CELL), Paragraph("<b>Journey code</b>", CELL), Paragraph("<b>What happens</b>", CELL),
            Paragraph("<b>Expected verdict</b>", CELL)]]
for p in PARCELS:
    summary.append([Paragraph(p["title"].split(":")[0], CELL), Paragraph(p["code"], CELLB), Paragraph(p["story"], CELL),
                    Paragraph(p["verdict"], CELLB)])
t = Table(summary, colWidths=[22 * mm, 30 * mm, 85 * mm, 43 * mm])
t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, RULE), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8EDF2")),
                       ("VALIGN", (0, 0), (-1, -1), "TOP")]))
story += [Spacer(1, 4), t, Spacer(1, 8)]
story.append(Paragraph(
    "If parcel A comes out as Stage S1 or S2 with a photo reason, the photos of two checkpoints were framed "
    "differently; that is the known framing limit, not a capture failure. If a verdict says Degraded, open the "
    "checkpoint in the console: usually the photos were dark or blurred and the weights were not entered.", P))

for p in PARCELS:
    story.append(PageBreak())
    story.append(Paragraph(p["title"], H1))
    story.append(Paragraph(f"Journey code <b>{p['code']}</b>. {p['story']} Expected verdict: <b>{p['verdict']}</b>.", P))
    i = p["ids"]
    labels = [label(p["code"], "journey code (stick on the box side)"), label(i["box"], "L2 box sticker = box seal QR"),
              label(i["tag"], "L3 item tag (on the item)"), label(i["fwd"], "L1 forward flyer seal (CP1 to CP3)"),
              label(i["ret"], "L1 return flyer seal (from CP4)"), label(i["serial"], "serial number (on the item)")]
    if "fwd_new" in i:
        labels.append(label(i["fwd_new"], "<b>tamper</b>: new flyer seal, stick before CP3"))
    if "box_new" in i:
        labels.append(label(i["box_new"], "<b>tamper</b>: new box sticker, stick before CP4"))
        labels.append(label(i["serial_new"], "<b>tamper</b>: serial of the swapped item"))
    story.append(grid(labels))
    story.append(Paragraph("What to enter at each checkpoint", H2))
    rows = [[Paragraph(h, CELLB) for h in ("CP", "Scan / enter", "Weights (g)", "Seal states", "Do this first")]]
    for k in range(1, 6):
        e = entries(p, k)
        seals = "<br/>".join(f"{l}: {sid or '(empty)'}" for l, sid, _ in e["seals"])
        states = "<br/>".join(f"{l}: {st}" for l, _, st in e["seals"])
        rows.append([Paragraph(f"<b>CP{k}</b><br/>{NAMES[k]}", CELL),
                     Paragraph(f"Box seal QR: {e['seal_qr']}<br/>Serial: {e['serial']}<br/>{seals}", CELL),
                     Paragraph(", ".join(f"{w:.1f}" for w in p["cps"][k]["w"]), CELL),
                     Paragraph(states, CELL), Paragraph(p["cps"][k]["do"] or "Nothing changes.", CELL)])
    t = Table(rows, colWidths=[24 * mm, 50 * mm, 26 * mm, 34 * mm, 46 * mm], repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, RULE), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8EDF2")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(KeepTogether([t]))

doc = SimpleDocTemplate(str(__import__("pathlib").Path(__file__).resolve().parent / "TriNetra_Test_Kit.pdf"), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm,
                        topMargin=14 * mm, bottomMargin=16 * mm, title="TriNetra-Link capture test kit")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print("ok")
