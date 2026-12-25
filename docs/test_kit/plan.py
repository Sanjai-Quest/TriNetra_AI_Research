"""The three test parcels: what to scan, type and do at each checkpoint (single source for the PDF and the check).

Follows the capture plan of protocol v3.1 (trinetra_link/topology.py, CAPTURE_PLAN): hubs (CP1, CP2, CP5) weigh,
the doorstep (CP3, CP4) does not; the item tag and serial are read only where the box is open (CP1, CP4, CP5).
"""
NAMES = {1: "Origin hub (packing)", 2: "Warehouse", 3: "Delivery to customer", 4: "Return pickup", 5: "Return hub"}
# Exactly as the "Sequence" list in the capture app shows them
APP_SEQUENCE = {1: "CP1: Origin hub (packing)", 2: "CP2: Warehouse (carrier sorting hub)",
                3: "CP3: Delivery handover to customer", 4: "CP4: Return pickup from customer", 5: "CP5: Return hub"}
WEIGHED = (1, 2, 5)
INSIDE = (1, 4, 5)
PARCELS = [
    dict(code="JRN-TEST-A01", title="Parcel A: nothing happens", expected="ATTR_CONFIRMED_LEGITIMATE",
         verdict="Legitimate (nothing changed)",
         story="A box travels out and back untouched. At the pickup the courier seal is cut (the customer opened the box) and the return seal goes on.",
         ids=dict(box="BOX-A01", tag="TAG-A01", fwd="FWD-A01", ret="RET-A01", serial="SN-A01"),
         cps={1: dict(w=[412.3, 412.5, 412.1], do="Put the item (with its tag) in the box, close the lid and stick FWD-A01 across the lid."),
              2: dict(w=[412.4, 412.2, 412.6], do=""), 3: dict(w=None, do=""),
              4: dict(w=None, do="Peel off FWD-A01 (the customer opened the box). Check the item, close the lid and stick RET-A01 across it."),
              5: dict(w=[412.3, 412.6, 412.2], do="")}),
    dict(code="JRN-TEST-B01", title="Parcel B: the delivery agent takes the item", expected="ATTR_STAGE_LAST_MILE",
         verdict="Stage S2: changed during delivery (delivery agent)",
         story="After the warehouse, the delivery agent cuts the courier seal, takes the item out and closes the box with a seal of his own.",
         ids=dict(box="BOX-B01", tag="TAG-B01", fwd="FWD-B01", ret="RET-B01", serial="SN-B01", fwd_new="FWD-B01-X"),
         cps={1: dict(w=[538.6, 538.9, 538.4], do="Put the item (with its tag) in the box, close the lid and stick FWD-B01 across the lid."),
              2: dict(w=[538.7, 538.5, 538.8], do=""),
              3: dict(w=None, do="Before CP3: peel off FWD-B01, take the item out (about 32 g), close the lid and stick FWD-B01-X across it."),
              4: dict(w=None, do="Peel off FWD-B01-X. The box is empty: set the item tag to MISSING and leave the serial empty. Close the lid, stick RET-B01 across it."),
              5: dict(w=[506.4, 506.2, 506.5], do="Item tag still MISSING, serial empty.")}),
    dict(code="JRN-TEST-C01", title="Parcel C: the customer swaps the item", expected="ATTR_STAGE_CONSUMER_CUSTODY",
         verdict="Stage S3: changed while with the customer",
         story="The box is delivered intact. Before the return pickup, the customer swaps the item for a lighter one and puts a new sticker on the box.",
         ids=dict(box="BOX-C01", tag="TAG-C01", fwd="FWD-C01", ret="RET-C01", serial="SN-C01", box_new="BOX-C01-X", serial_new="SN-FAKE-C"),
         cps={1: dict(w=[655.0, 655.3, 654.8], do="Put the item (with its tag) in the box, close the lid and stick FWD-C01 across the lid."),
              2: dict(w=[655.2, 654.9, 655.1], do=""), 3: dict(w=None, do=""),
              4: dict(w=None, do="Before CP4: swap the item for one about 45 g lighter (move the tag over) and stick BOX-C01-X over the box sticker. The new item's serial is SN-FAKE-C. Peel off FWD-C01, close the lid, stick RET-C01 across it."),
              5: dict(w=[610.3, 610.5, 610.2], do="")}),
]


def entries(p, k):
    """What the operator enters at checkpoint k: weights, serial, layered seals [(layer, id, state)]."""
    i = p["ids"]
    box, serial, tag, tag_state, fwd = i["box"], i["serial"], i["tag"], "INTACT", i["fwd"]
    if p["code"] == "JRN-TEST-B01" and k >= 3:
        fwd = i["fwd_new"]
        if k >= 4:
            tag, tag_state, serial = None, "MISSING", None
    if p["code"] == "JRN-TEST-C01" and k >= 4:
        box, serial = i["box_new"], i["serial_new"]
    seals = [("L1_FWD", fwd, "INTACT")] if k <= 3 else [("L1_RET", i["ret"], "INTACT")]
    seals.append(("L2_BOX", box, "INTACT"))
    if k in INSIDE:
        seals.append(("L3_ITEM", tag, tag_state))
    return dict(weights=p["cps"][k]["w"] if k in WEIGHED else None, seal_qr=box,
                serial=serial if k in INSIDE else None, seals=seals)
