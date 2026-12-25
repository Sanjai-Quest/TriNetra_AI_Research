"""Capture steps sheet: QR labels and, for every checkpoint, exactly what to enter in each section of the app."""
import io
import sys
from pathlib import Path

import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from plan import APP_SEQUENCE, PARCELS, entries  # noqa: E402

INK, TAPE, SOFT, RULE = (colors.HexColor(c) for c in ("#172033", "#F2B705", "#4A5568", "#C5CED8"))
HEAD = colors.HexColor("#E8EDF2")
H1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=INK, spaceAfter=6)
CP = ParagraphStyle("cp", fontName="Helvetica-Bold", fontSize=11.5, leading=14, textColor=INK)
C = ParagraphStyle("c", fontName="Helvetica", fontSize=8.6, leading=11, textColor=INK)
CB = ParagraphStyle("cb", parent=C, fontName="Helvetica-Bold")
LAB = ParagraphStyle("l", fontName="Helvetica-Bold", fontSize=9.5, leading=11, alignment=1, textColor=INK)
SUB = ParagraphStyle("s", fontName="Helvetica", fontSize=7.4, leading=9, alignment=1, textColor=SOFT)

FIELD = {
    "L1_FWD": lambda k: "Courier seal you put across the lid" if k == 1 else "Courier seal on the box",
    "L1_RET": lambda k: "Return seal you put across the lid" if k == 4 else "Return seal on the box",
    "L2_BOX": lambda k: "Box sticker (on the side of the box)",
    "L3_ITEM": lambda k: "Item tag (on the item inside)",
}
WHERE = {"code": "box front", "box": "box front", "tag": "on the item", "serial": "on the item",
         "fwd": "stick across the lid at CP1<br/>= Seal close-up photo, CP1-CP3", "ret": "keep aside until CP4<br/>= Seal close-up photo, CP4-CP5"}


def qr(value, size=27 * mm):
    buf = io.BytesIO()
    qrcode.make(value, box_size=10, border=2).save(buf, format="PNG")
    buf.seek(0)
    return Image(buf, width=size, height=size)


def label(value, sub):
    t = Table([[qr(value)], [Paragraph(value, LAB)], [Paragraph(sub, SUB)]], colWidths=[42 * mm])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, INK), ("LINEABOVE", (0, 0), (-1, 0), 4, TAPE),
                           ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("TOPPADDING", (0, 0), (-1, -1), 2),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    return t


def e_seal(p, k):
    return next(sid for layer, sid, _ in entries(p, k)["seals"] if layer.startswith("L1"))


def kv(pairs):
    """'Field: value' lines, value in bold."""
    return Paragraph("<br/>".join(f"{k}: <b>{v}</b>" for k, v in pairs), C)


def card(p, k):
    e = entries(p, k)
    w = e["weights"]
    rows = [[Paragraph(f"CP{k}", CP), Paragraph(f"Before: {p['cps'][k]['do']}" if p["cps"][k]["do"] else "Before: nothing", C)]]
    rows.append([Paragraph("1. Checkpoint Setup", CB), kv([("Journey Code", p["code"]), ("Sequence", APP_SEQUENCE[k]),
                                                           ("Login token", "test123")])])
    rows.append([Paragraph("2. Photos", CB), kv([("Surface Side 1", "Top (courier seal across the lid) &gt; Take Photo"),
                                                ("Surface Side 2", "Front (box sticker) &gt; Take Photo"),
                                                ("Surface Side 3", f"Seal close-up (close photo of the {e_seal(p, k)} label) &gt; Take Photo")])])
    if w:
        pairs = [("How was it weighed?", "Typed from a scale display (three readings)"), ("Scale ID", "KITCHEN-1"),
                 ("Reading 1", f"scale reading (e.g. {w[0]:.1f})"), ("Reading 2", f"scale reading (e.g. {w[1]:.1f})"),
                 ("Reading 3", f"scale reading (e.g. {w[2]:.1f})")]
        if k != 1:
            pairs.append(("Packaging added here (g)", "0"))
        rows.append([Paragraph("3. Weight", CB), kv(pairs)])
    else:
        rows.append([Paragraph("3. Weight", CB), Paragraph("Not weighed: skip", C)])
    ids = []
    for layer, sid, st in e["seals"]:
        ids.append((FIELD[layer](k), f"{sid or 'empty'} | {st}"))
    if k in (1, 4, 5):
        ids.append(("Item serial number", e["serial"] or "empty"))
        ids.append(("IMEI (phones only)", "empty"))
    if k == 2:
        ids.append(("I replaced a damaged courier seal here", "unticked"))
    if k == 3:
        ids.append(("Open-box delivery", "unticked"))
    if k in (3, 4):
        ids.append(("Customer code", "empty"))
    ids += [("How were the IDs read?", "Scanned"), ("Glare over a seal or defect?", "No"), ("Notes", "empty")]
    rows.append([Paragraph("4. Seals and IDs", CB), kv(ids)])
    rows.append([Paragraph("5. Submit", CB), Paragraph("<b>Submit Checkpoint Observation</b> &gt; wait for the green box", C)])
    t = Table(rows, colWidths=[30 * mm, 150 * mm])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.9, INK), ("LINEBEFORE", (0, 0), (0, -1), 5, TAPE),
                           ("INNERGRID", (0, 0), (-1, -1), 0.4, RULE), ("BACKGROUND", (0, 0), (-1, 0), HEAD),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


story = []
for n, p in enumerate(PARCELS):
    if n:
        story.append(PageBreak())
    story.append(Paragraph(f"{p['title'].split(':')[0]}: {p['code']}", H1))
    i = p["ids"]
    labels = [label(p["code"], WHERE["code"]), label(i["box"], WHERE["box"]), label(i["tag"], WHERE["tag"]),
              label(i["serial"], WHERE["serial"]), label(i["fwd"], WHERE["fwd"]), label(i["ret"], WHERE["ret"])]
    if "fwd_new" in i:
        labels.append(label(i["fwd_new"], "keep aside until CP3<br/>= Seal close-up photo, CP3"))
    if "box_new" in i:
        labels += [label(i["box_new"], "keep aside until CP4"), label(i["serial_new"], "keep aside until CP4")]
    grid = [labels[j:j + 4] + [""] * (4 - len(labels[j:j + 4])) for j in range(0, len(labels), 4)]
    g = Table(grid, colWidths=[45 * mm] * 4, hAlign="LEFT")
    g.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    story += [g, Spacer(1, 4)]
    for k in range(1, 6):
        story += [KeepTogether([card(p, k)]), Spacer(1, 5)]
    story.append(Paragraph(f"Console: <b>{p['code']}</b> &gt; Analyze journey &gt; expected: <b>{p['verdict']}</b>", C))


def footer(c, doc):
    c.saveState()
    c.setFont("Helvetica", 7.5)
    c.setFillColor(SOFT)
    c.drawRightString(195 * mm, 9 * mm, f"Page {doc.page}")
    c.restoreState()


out = HERE / "TriNetra_Capture_Steps.pdf"
SimpleDocTemplate(str(out), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=12 * mm, bottomMargin=14 * mm,
                  title="TriNetra-Link capture steps").build(story, onFirstPage=footer, onLaterPages=footer)
print(out)
