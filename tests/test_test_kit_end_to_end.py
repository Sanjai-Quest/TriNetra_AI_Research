"""The printed test kit, run end to end: each parcel goes through the capture API checkpoint by checkpoint with the
fields the capture plan asks for (no doorstep weights, no item tag or serial at CP2 and CP3), the server reads the
seal QR codes off the photos, and the console reaches the verdict the kit promises.

Photos are drawn boxes carrying the kit's real QR labels: the courier seal on the TOP and SEAL faces, the box sticker
on the FRONT face. The courier seal changes at the pickup (return seal), which must not count against the customer.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone

import cv2
import numpy as np
import pytest
import qrcode
from fastapi.testclient import TestClient

from trinetra_link.config import REPO_ROOT

sys.path.insert(0, str(REPO_ROOT / "docs" / "test_kit"))
from plan import PARCELS, entries  # noqa: E402

TOKEN = "kit-test-token"


def _qr(text: str, px: int) -> np.ndarray:
    img = qrcode.make(text, box_size=10, border=2).convert("L")
    q = cv2.resize(np.array(img), (px, px), interpolation=cv2.INTER_NEAREST)
    return (40 + q.astype(np.float32) * (170 / 255)).astype(np.uint8)  # printed label: no pure white or black


def _face(code: str, side: str, k: int, seal: str, box: str) -> bytes:
    """One photo of one face of the box at checkpoint k (texture fixed per box, small pose and light change per k)."""
    rng = np.random.default_rng(int(hashlib.sha1(f"{code}:{side}".encode()).hexdigest()[:8], 16))
    h, w = 720, 960
    img = np.full((h, w), 178, np.uint8)
    img = cv2.add(img, rng.integers(0, 22, (h, w), dtype=np.uint8))
    cv2.rectangle(img, (60, 50), (w - 60, h - 50), 95, 4)
    if side == "top":
        cv2.line(img, (60, h // 2), (w - 60, h // 2), 120, 3)  # lid seam
        q = _qr(seal, 260)
        img[h // 2 - 130:h // 2 + 130, w // 2 - 130:w // 2 + 130] = q
    elif side == "seal":
        q = _qr(seal, 480)
        img[120:600, 240:720] = q
    else:  # front: box sticker and journey code
        img[150:450, 120:420] = _qr(box, 300)
        img[180:420, 560:800] = _qr(code, 240)
    j = np.random.default_rng(k * 7 + len(side))
    m = np.float32([[1, 0, j.uniform(-3, 3)], [0, 1, j.uniform(-3, 3)]])
    img = cv2.warpAffine(img, m, (w, h), borderMode=cv2.BORDER_REPLICATE)
    img = cv2.convertScaleAbs(img, alpha=j.uniform(0.96, 1.04), beta=j.uniform(-4, 4))
    ok, buf = cv2.imencode(".jpg", cv2.cvtColor(img, cv2.COLOR_GRAY2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
    return buf.tobytes()


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DEVICE_INGEST_TOKEN", TOKEN)
    monkeypatch.delenv("TRINETRA_OPERATORS_FILE", raising=False)
    monkeypatch.setenv("TRINETRA_DB_PATH", str(tmp_path / "store.sqlite"))
    monkeypatch.setenv("TRINETRA_REAL_INPUTS_DIR", str(tmp_path / "Real_Inputs"))
    from trinetra_link.ingest.api import app
    return TestClient(app)


def _submit(client, p, k):
    e = entries(p, k)
    seal = next(sid for layer, sid, _ in e["seals"] if layer.startswith("L1"))
    files, hashes, meta_ph = [], {}, {}
    t = datetime(2026, 12, 25, 9, tzinfo=timezone(timedelta(hours=5, minutes=30))) + timedelta(hours=6 * k)
    for side in ("top", "front", "seal"):
        b = _face(p["code"], side, k, seal, e["seal_qr"])
        files.append(("files", (f"{side}.jpg", b, "image/jpeg")))
        hashes[f"{side}.jpg"] = hashlib.sha256(b).hexdigest()
        meta_ph[f"{side}.jpg"] = {"captured_at": t.isoformat(), "lat": None, "lon": None}
    weighed = e["weights"] is not None
    meta = {
        "journey_code": p["code"], "cp_index": k, "ts_utc": t.isoformat(),
        "weights_g": e["weights"] or [], "scale_id": "KITCHEN-1" if weighed else None,
        "scale_status": "MANUAL" if weighed else "NOT_WEIGHED",
        "seal_qr": e["seal_qr"], "serial": e["serial"], "imei": None, "identifier_source": "scanned",
        "glare_reported": False,
        "seals": [{"layer": layer, "seal_id_read": sid, "state": st} for layer, sid, st in e["seals"]],
        "client_hashes": hashes, "photo_meta": meta_ph,
    }
    r = client.post(f"/journeys/{p['code']}/checkpoints/{k}", files=files, data={"data": json.dumps(meta)},
                    headers={"X-Device-Token": TOKEN})
    assert r.status_code == 201, r.text
    return r.json()


@pytest.mark.parametrize("parcel", PARCELS, ids=[p["code"] for p in PARCELS])
def test_kit_parcel_reaches_its_expected_verdict(client, monkeypatch, tmp_path, parcel):
    plan = client.get("/capture-plan").json()["checkpoints"]
    assert [c["records"] for c in plan if c["k"] in (3, 4)] and all("weight" not in c["records"] for c in plan if c["k"] in (3, 4))
    client.post("/journeys", json={"journey_code": parcel["code"]}, headers={"X-Device-Token": TOKEN})
    for k in range(1, 6):
        out = _submit(client, parcel, k)
        cp = out["checkpoint"]
        if k in (3, 4):
            assert cp["weights_g"] == [] and cp["scale_status"] == "NOT_WEIGHED"
        assert cp["photo_id_check"].startswith("confirmed"), cp["photo_id_check"]

    monkeypatch.setenv("TRINETRA_CONSOLE_CAPTURES_ONLY", "1")
    from trinetra_link.console import app as console
    jids = [j["id"] for j in console.list_journeys()]
    assert jids == [f"real:{parcel['code']}"]
    res = console.analyze(jids[0])
    assert res["verdict"]["label"] == parcel["expected"], res["verdict"]


def test_typed_old_seal_id_is_caught_by_the_photo(client):
    """A delivery agent who types the original seal ID while the box carries his own seal is flagged."""
    p = PARCELS[1]
    client.post("/journeys", json={"journey_code": "JRN-LIE-1"}, headers={"X-Device-Token": TOKEN})
    q = dict(p, code="JRN-LIE-1")
    for k in (1, 2):
        _submit(client, q, k)
    e = entries(q, 3)
    files = []
    for side in ("top", "front", "seal"):
        files.append(("files", (f"{side}.jpg", _face("JRN-LIE-1", side, 3, "FWD-B01-X", e["seal_qr"]), "image/jpeg")))
    meta = {"journey_code": "JRN-LIE-1", "cp_index": 3, "weights_g": [], "scale_status": "NOT_WEIGHED",
            "seal_qr": e["seal_qr"], "identifier_source": "typed",
            "seals": [{"layer": "L1_FWD", "seal_id_read": "FWD-B01", "state": "INTACT"},
                      {"layer": "L2_BOX", "seal_id_read": e["seal_qr"], "state": "INTACT"}]}
    r = client.post("/journeys/JRN-LIE-1/checkpoints/3", files=files, data={"data": json.dumps(meta)},
                    headers={"X-Device-Token": TOKEN}).json()
    assert r["checkpoint"]["photo_id_check"].startswith("conflict")
    assert "FWD-B01-X" in r["checkpoint"]["photo_id_check"]
    assert any("do not match the QR codes" in w for w in r["warnings"])


def test_photo_conflict_counts_as_a_seal_change():
    """An ID typed against what the photos show is not taken at its word: the checkpoint reads as changed."""
    from trinetra_link.console.app import _load
    from trinetra_link.eval.pipeline import predict_trinetra_link

    _, j = _load(REPO_ROOT / "TriNetra_Demo_Inputs" / "input1_Legitimate")
    base = predict_trinetra_link(j, theta=0.70, visual_threshold=0.08, visual_method="local").label
    assert base == "ATTR_CONFIRMED_LEGITIMATE"
    j.checkpoints[2].photo_id_check = "conflict: entered L1_FWD FWD-X; photos show FWD-Y"
    assert predict_trinetra_link(j, theta=0.70, visual_threshold=0.08, visual_method="local").label == "ATTR_STAGE_LAST_MILE"


def test_customer_code_co_signs_the_doorstep_and_a_delivery_dispute_is_analysed_to_cp3(client, monkeypatch):
    p = dict(PARCELS[0], code="JRN-OTP-1")
    r = client.post("/journeys", json={"journey_code": "JRN-OTP-1", "metadata": {"handover_code": "4821"}},
                    headers={"X-Device-Token": TOKEN})
    assert "handover_code" not in r.json()["journey"]["metadata"]  # only the hash is kept
    for k in (1, 2):
        _submit(client, p, k)
    out = _submit_with_code(client, p, 3, "4821")
    assert out["checkpoint"]["customer_check"] == "confirmed"

    monkeypatch.setenv("TRINETRA_CONSOLE_CAPTURES_ONLY", "1")
    from trinetra_link.console import app as console
    res = console.analyze("real:JRN-OTP-1")
    assert res["analysed_up_to"] == 3
    assert res["verdict"]["label"] == "ATTR_CONFIRMED_LEGITIMATE" and "up to CP3" in res["verdict"]["title"]

    out4 = _submit_with_code(client, p, 4, "0000")
    assert out4["checkpoint"]["customer_check"] == "wrong code"
    assert any("not co-signed" in w for w in out4["warnings"])


def _submit_with_code(client, p, k, code):
    e = entries(p, k)
    seal = next(sid for layer, sid, _ in e["seals"] if layer.startswith("L1"))
    files = [("files", (f"{s}.jpg", _face(p["code"], s, k, seal, e["seal_qr"]), "image/jpeg")) for s in ("top", "front", "seal")]
    t = datetime(2026, 12, 25, 9, tzinfo=timezone(timedelta(hours=5, minutes=30))) + timedelta(hours=6 * k)
    meta = {"journey_code": p["code"], "cp_index": k, "weights_g": [], "scale_status": "NOT_WEIGHED", "ts_utc": t.isoformat(),
            "seal_qr": e["seal_qr"], "serial": e["serial"], "identifier_source": "scanned", "customer_code": code,
            "seals": [{"layer": layer, "seal_id_read": sid, "state": st} for layer, sid, st in e["seals"]]}
    r = client.post(f"/journeys/{p['code']}/checkpoints/{k}", files=files, data={"data": json.dumps(meta)},
                    headers={"X-Device-Token": TOKEN})
    assert r.status_code == 201, r.text
    return r.json()
