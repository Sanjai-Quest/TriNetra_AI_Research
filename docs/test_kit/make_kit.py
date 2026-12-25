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
story.append(Paragraph("Set up once (15 minutes)", H2))
story.append(Paragraph(
    "<b>1. Three boxes and three items.</b> Any small cardboard boxes; any small items (a pen, a charger, a soap). For "
    "parcel C also keep a second, lighter item for the swap.<br/>"
    "<b>2. Labels.</b> Print the parcel pages and cut out the labels. On each box: journey code and box sticker on the "
    "FRONT, the item tag and serial label on the item (tape or tie), the courier seal goes across the lid when the box "
    "is packed at CP1. Keep the return seals and the labels marked <b>tamper</b> aside.<br/>"
    "<b>3. Photo spot.</b> One table, steady light (daylight or a white lamp, no flash). Mark where the box stands with "
    "tape on the table and photograph from the same place every time (a phone stand helps). The system compares photos "
    "between checkpoints, so a moved box or a different angle can look like tampering.<br/>"
    "<b>4. Scale.</b> Use a real kitchen scale and type what it shows: the weights in the cards are only examples, "
    "your boxes will weigh differently. If you have no scale, type the card values and say so when you report the test.<br/>"
    "<b>5. Laptop.</b> Capture server running with token <b>test123</b>, console running (<b>--captures-only</b>), "
    "phone connected (<b>adb reverse tcp:8000 tcp:8000</b>), app open, token <b>test123</b>.", P))
story.append(Paragraph("Fastest order: one checkpoint at a time, all three boxes", H2))
story.append(Paragraph(
    "Set <b>Sequence</b> once per round and do box A, B, C in turn. For each box:<br/>"
    "<b>a.</b> Press <b>Scan all labels</b> and move the camera slowly over the front (journey code, box sticker), the "
    "lid (seal) and, at CP1, CP4 and CP5, the item (tag, serial). Each code lands in its field; press Done.<br/>"
    "<b>b.</b> Photos: Top, Front, Seal close-up (the app moves to the next side by itself).<br/>"
    "<b>c.</b> Weight at CP1, CP2, CP5: \"Typed from a scale display (three readings)\", Scale ID KITCHEN-1, lift the "
    "box off and on between readings. CP3 and CP4 have no weight.<br/>"
    "<b>d.</b> Set any state the card marks (MISSING) and press <b>Submit</b>. The form clears for the next box.", P))
rounds = [["Round", "Sequence", "Before the round"],
          ["1", "CP1: Origin hub (packing)", "Scan the item, put it in, close the lid, stick the courier seal (FWD-) across it."],
          ["2", "CP2: Warehouse (carrier sorting hub)", "Nothing."],
          ["3", "CP3: Delivery handover to customer", "Box B: peel FWD-B01, take the item out, close, stick FWD-B01-X."],
          ["4", "CP4: Return pickup from customer", "All boxes: peel the courier seal. Box C: swap in the lighter item with "
           "SN-FAKE-C, stick BOX-C01-X over the box sticker. Scan inside (box B: item tag MISSING, no serial), close, "
           "stick the return seal (RET-)."],
          ["5", "CP5: Return hub", "Nothing."]]
t = Table([[Paragraph(f"<b>{c}</b>" if r == 0 else c, CELL) for c in row] for r, row in enumerate(rounds)],
          colWidths=[14 * mm, 52 * mm, 114 * mm])
t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, RULE), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8EDF2")),
                       ("VALIGN", (0, 0), (-1, -1), "TOP")]))
story += [t, Spacer(1, 4)]
story.append(Paragraph("About 3 minutes per box per round: 15 submissions, under an hour in total.", P))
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

story.append(PageBreak())
story.append(Paragraph("For the paper: what to keep", H1))
story.append(Paragraph(
    "Take these screenshots as you go (phone: power + volume down; laptop: Win + Shift + S). Name them as listed.", P))
shots = [["File name", "Where", "What it shows"],
         ["P1_cp1_form.png", "Phone, round 1, box A", "CP1 form filled in: photos checked, weights, every ID"],
         ["P2_cp1_accepted.png", "Phone, after Submit", "Green \"Checkpoint Accepted\" box with the evidence fingerprint and the photo ID check"],
         ["P3_cp3_doorstep.png", "Phone, round 3, box B", "Doorstep form: \"Not weighed\", only the courier seal and box sticker"],
         ["P4_cp4_return.png", "Phone, round 4, box C", "Return check: return seal, new box sticker, fake serial"],
         ["C1_list.png", "Console", "The three journeys under Your captures"],
         ["C2_A_verdict.png", "Console, A, after Analyze", "Nothing changed: all five stations green"],
         ["C3_B_verdict.png", "Console, B", "Changed during delivery: S2 marked, the customer cleared"],
         ["C4_B_cp3_photos.png", "Console, B, click CP3", "Seal close-up at CP1 next to CP3: different seal"],
         ["C5_C_verdict.png", "Console, C", "Changed while with the customer: S3 marked"],
         ["C6_C_cp4_photos.png", "Console, C, click CP4", "Front at CP1 next to CP4: new box sticker"],
         ["R_A.pdf, R_B.pdf, R_C.pdf", "Console, Download report", "The evidence report of each journey"]]
t = Table([[Paragraph(f"<b>{c}</b>" if r == 0 else c, CELL) for c in row] for r, row in enumerate(shots)],
          colWidths=[44 * mm, 46 * mm, 90 * mm])
t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, RULE), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8EDF2")),
                       ("VALIGN", (0, 0), (-1, -1), "TOP")]))
story += [t, Spacer(1, 6)]
story.append(Paragraph(
    "The data itself is saved on the laptop: <b>Real_Inputs\\JRN-TEST-A01\\</b> (and B01, C01) holds the original "
    "photos, the stamped photos, journey.json and readings.csv. Keep these folders with the screenshots; they are the "
    "test record.", P))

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
