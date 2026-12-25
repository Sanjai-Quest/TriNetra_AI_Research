"""The three test parcels: what to scan, type and do at each checkpoint (single source for the PDF and the check)."""
NAMES = {1: "Origin hub", 2: "Warehouse", 3: "Delivery to customer", 4: "Return pickup", 5: "Return hub"}
PARCELS = [
    dict(code="JRN-TEST-A01", title="Parcel A: nothing happens", expected="ATTR_CONFIRMED_LEGITIMATE",
         verdict="Legitimate (nothing changed)",
         story="A box travels out and back untouched.",
         ids=dict(box="BOX-A01", tag="TAG-A01", fwd="FWD-A01", ret="RET-A01", serial="SN-A01"),
         cps={k: dict(w=w, do="") for k, w in {1: [412.3, 412.5, 412.1], 2: [412.4, 412.2, 412.6],
              3: [412.2, 412.5, 412.3], 4: [412.4, 412.1, 412.5], 5: [412.3, 412.6, 412.2]}.items()}),
    dict(code="JRN-TEST-B01", title="Parcel B: the delivery agent takes the item", expected="ATTR_STAGE_LAST_MILE",
         verdict="Stage S2: changed during delivery (delivery agent)",
         story="After the warehouse, the delivery agent opens the flyer, takes the item out and re-seals the flyer with a new seal.",
         ids=dict(box="BOX-B01", tag="TAG-B01", fwd="FWD-B01", ret="RET-B01", serial="SN-B01", fwd_new="FWD-B01-X"),
         cps={1: dict(w=[538.6, 538.9, 538.4], do=""), 2: dict(w=[538.7, 538.5, 538.8], do=""),
              3: dict(w=[506.2, 506.5, 506.1], do="Before CP3: take the item out (about 32 g) and stick FWD-B01-X over the flyer. Leave the item tag field empty and set it to MISSING."),
              4: dict(w=[506.3, 506.1, 506.4], do="Item tag still MISSING."),
              5: dict(w=[506.4, 506.2, 506.5], do="Item tag still MISSING.")}),
    dict(code="JRN-TEST-C01", title="Parcel C: the customer swaps the item", expected="ATTR_STAGE_CONSUMER_CUSTODY",
         verdict="Stage S3: changed while with the customer",
         story="The box is delivered intact. Before the return pickup, the customer swaps the item for a lighter one and puts a new sticker on the box.",
         ids=dict(box="BOX-C01", tag="TAG-C01", fwd="FWD-C01", ret="RET-C01", serial="SN-C01", box_new="BOX-C01-X", serial_new="SN-FAKE-C"),
         cps={1: dict(w=[655.0, 655.3, 654.8], do=""), 2: dict(w=[655.2, 654.9, 655.1], do=""), 3: dict(w=[655.1, 655.3, 654.9], do=""),
              4: dict(w=[610.4, 610.1, 610.6], do="Before CP4: swap the item (about 45 g lighter) and stick BOX-C01-X over the box sticker. The item shows serial SN-FAKE-C."),
              5: dict(w=[610.3, 610.5, 610.2], do="")}),
]


def entries(p, k):
    """What the operator enters at checkpoint k: seal_qr, serial, layered seals [(layer, id, state)]."""
    i = p["ids"]
    box, serial, tag, tag_state, fwd = i["box"], i["serial"], i["tag"], "INTACT", i["fwd"]
    if p["code"] == "JRN-TEST-B01" and k >= 3:
        tag, tag_state = None, "MISSING"
        fwd = i["fwd_new"]
    if p["code"] == "JRN-TEST-C01" and k >= 4:
        box, serial = i["box_new"], i["serial_new"]
    seals = []
    if k <= 3:
        seals.append(("L1_FWD", fwd, "INTACT"))
    else:
        seals.append(("L1_RET", i["ret"], "INTACT"))
    seals += [("L2_BOX", box, "INTACT"), ("L3_ITEM", tag, tag_state)]
    return dict(seal_qr=box, serial=serial, seals=seals)
