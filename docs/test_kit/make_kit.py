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
from plan import APP_SEQUENCE, NAMES, PARCELS, WEIGHED, entries  # noqa: E402

INK = colors.HexColor("#172033")
# Field names exactly as the capture app labels them
FIELD = {
    "L1_FWD": lambda k: "Courier seal you put across the lid" if k == 1 else "Courier seal on the box",
    "L1_RET": lambda k: "Return seal you put across the lid" if k == 4 else "Return seal on the box",
    "L2_BOX": lambda k: "Box sticker (on the side of the box)",
    "L3_ITEM": lambda k: "Item tag (on the item inside)",
}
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
    "file (or show the QR codes on a laptop screen and scan them from there). Cut out the labels of each parcel. Stick "
    "the journey code and the box sticker on the FRONT of the box, the item tag on whatever is inside, and the courier "
    "seal across the lid so that opening the box breaks it. Keep the return seal and the labels marked <b>tamper</b> "
    "aside until the step that uses them.", P))
story.append(Paragraph("Before you start", H2))
story.append(Paragraph(
    "1. The capture server and the console are running on the laptop, and the phone reaches the app at "
    "<b>http://localhost:8000</b> (after <b>adb reverse tcp:8000 tcp:8000</b>). Token: <b>test123</b>.<br/>"
    "2. Weights only at the hubs (CP1, CP2, CP5): weigh the box on a kitchen scale three times, or type the three "
    "weights in the tables. Pick <b>Typed from a scale display</b>, scale ID <b>KITCHEN-1</b>. CP3 and CP4 are at the "
    "customer's door, so the app does not ask for a weight there.<br/>"
    "3. Photos: at every checkpoint take TOP (the lid with the seal), FRONT (the box sticker) and SEAL (close-up of "
    "the seal) from the same spot. From CP2 on, line the box up with the faint photo the app shows.<br/>"
    "4. The app shows only what the checkpoint can see. CP2 and CP3 see the outside of the closed box: courier seal "
    "and box sticker. The item tag and serial are entered at CP1, CP4 and CP5, where the box is open.<br/>"
    "5. After CP5, refresh the console at <b>http://127.0.0.1:8600</b>, find the journey under \"Your captures\" "
    "and press <b>Analyze</b>.", P))
story.append(Paragraph("In the app, at every checkpoint", H2))
story.append(Paragraph(
    "Do the parcels one at a time, in this order: A, B, C. For each parcel go through the five checkpoints in order "
    "(step 1 to step 5); the app refuses a checkpoint whose previous one is missing.<br/>"
    "<b>1.</b> Journey Code: scan the journey code label (the same code for all five steps of a parcel).<br/>"
    "<b>2.</b> Sequence: pick the checkpoint named in the parcel's table, for example <b>CP1: Origin hub (packing)</b>.<br/>"
    "<b>3.</b> Login token: <b>test123</b> (the app remembers it).<br/>"
    "<b>4.</b> Photos: choose <b>Top (courier seal across the lid)</b>, take the photo; then <b>Front (box sticker)</b>; "
    "then <b>Seal close-up</b>. Retake any photo the app marks \"Retake recommended\".<br/>"
    "<b>5.</b> Weight (CP1, CP2, CP5 only): How was it weighed? <b>Typed from a scale display (three readings)</b>, "
    "Scale ID <b>KITCHEN-1</b>, then the three readings. At CP3 and CP4 the app says \"Not weighed\": skip it.<br/>"
    "<b>6.</b> Seals and IDs: press Scan next to each field the app shows and scan the label from the table; set the state "
    "only where the table says something other than INTACT. Leave the customer code empty.<br/>"
    "<b>7.</b> Press <b>Submit Checkpoint Observation</b> and wait for the green \"Checkpoint Accepted\" box, then go to the next step.", P))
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
    story.append(Paragraph(f"Journey code <b>{p['code']}</b> for all five steps. {p['story']} Expected verdict: <b>{p['verdict']}</b>.", P))
    i = p["ids"]
    labels = [label(p["code"], "journey code (box front)"), label(i["box"], "box sticker (box front)"),
              label(i["tag"], "item tag (on the item)"), label(i["fwd"], "courier seal (across the lid, CP1)"),
              label(i["ret"], "return seal (across the lid, CP4)"), label(i["serial"], "serial number (on the item)")]
    if "fwd_new" in i:
        labels.append(label(i["fwd_new"], "<b>tamper</b>: agent's own seal, before CP3"))
    if "box_new" in i:
        labels.append(label(i["box_new"], "<b>tamper</b>: new box sticker, stick before CP4"))
        labels.append(label(i["serial_new"], "<b>tamper</b>: serial of the swapped item"))
    story.append(grid(labels))
    story.append(Paragraph("Checkpoint by checkpoint", H2))
    story.append(Paragraph("Each box is one submission in the app. Do the boxes in order, top to bottom.", P))
    for k in range(1, 6):
        e = entries(p, k)
        rows = [[Paragraph("<b>Field in the app</b>", CELL), Paragraph("<b>Scan this label</b>", CELL),
                 Paragraph("<b>State</b>", CELL)]]
        rows.append([Paragraph("Journey Code", CELL), Paragraph(f"<b>{p['code']}</b>", CELL), Paragraph("", CELL)])
        for layer, sid, st in e["seals"]:
            name = FIELD[layer](k)
            rows.append([Paragraph(name, CELL), Paragraph(f"<b>{sid}</b>" if sid else "leave empty", CELL),
                         Paragraph(st if st == "INTACT" else f"<b>{st}</b>", CELL)])
        if k in (1, 4, 5):
            rows.append([Paragraph("Item serial number", CELL),
                         Paragraph(f"<b>{e['serial']}</b>" if e["serial"] else "leave empty", CELL), Paragraph("", CELL)])
        ids = Table(rows, colWidths=[62 * mm, 50 * mm, 26 * mm])
        ids.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, RULE),
                                 ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8EDF2")),
                                 ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        w = e["weights"]
        weight = (f"In \"How was it weighed?\" pick <b>Typed from a scale display (three readings)</b>. Type <b>KITCHEN-1</b> "
                  f"in the Scale ID box. Readings 1, 2, 3: <b>{w[0]:.1f}</b>, <b>{w[1]:.1f}</b>, <b>{w[2]:.1f}</b>. "
                  f"Leave \"Packaging added here\" at 0.") if w else \
                 "No weight here. The app shows \"Not weighed\"; skip it."
        before = p["cps"][k]["do"] or "Nothing to do to the box."
        body = [
            Paragraph(f"<b>Step {k} of 5.</b>  In <b>Sequence</b> pick: <b>{APP_SEQUENCE[k]}</b>",
                      ParagraphStyle("st", parent=P, fontSize=10.5, leading=14, spaceAfter=3)),
            Paragraph(f"<b>Before you start:</b> {before}", P),
            Paragraph("<b>Photos:</b> Top (courier seal across the lid), then Front (box sticker), then Seal close-up.", P),
            Paragraph(f"<b>Weight:</b> {weight}", P),
            Paragraph("<b>Seals and IDs:</b> press Scan next to each field and scan the label:", P),
            ids, Spacer(1, 3),
            Paragraph("<b>Leave as they are:</b> \"I replaced a damaged courier seal\" unticked, How were the IDs read = "
                      "Scanned, Glare = No, Notes empty.", P),
            Paragraph("<b>Then:</b> press <b>Submit Checkpoint Observation</b> and wait for the green box.", P),
        ]
        card = Table([[body]], colWidths=[180 * mm])
        card.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.9, INK), ("LINEBEFORE", (0, 0), (0, -1), 5, TAPE),
                                  ("LEFTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 6),
                                  ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        story += [KeepTogether([card]), Spacer(1, 6)]
    story.append(Paragraph(f"After step 5: open the console, click <b>{p['code']}</b> under Your captures and press "
                           f"<b>Analyze journey</b>. Expected: <b>{p['verdict']}</b>.", P))

doc = SimpleDocTemplate(str(__import__("pathlib").Path(__file__).resolve().parent / "TriNetra_Test_Kit.pdf"), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm,
                        topMargin=14 * mm, bottomMargin=16 * mm, title="TriNetra-Link capture test kit")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print("ok")
