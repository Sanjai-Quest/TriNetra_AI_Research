"""Run the three test-kit parcels against a running capture server, without the phone.

Every checkpoint is submitted exactly as the phone app would submit it (same fields, same capture plan), with
photos of a drawn box that carries the kit's real QR labels: the courier seal on the TOP and SEAL faces, the box
sticker and journey code on the FRONT face. The journeys then appear in the console under "Your captures".

These are generated photos, so the run checks the software path (capture API, evidence chain, photo ID check,
console verdicts). It does not replace photographing a real box with the phone.

Usage (capture server running in another window, with the same token):
    python docs/test_kit/run_kit.py                       # http://127.0.0.1:8000, token test123
    python docs/test_kit/run_kit.py --token mytoken --server http://127.0.0.1:8000
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import cv2
import numpy as np
import qrcode

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE.parent.parent))  # this repository's trinetra_link, not another installed copy
from plan import PARCELS, entries  # noqa: E402

IST = timezone(timedelta(hours=5, minutes=30))


def _qr(text: str, px: int) -> np.ndarray:
    img = qrcode.make(text, box_size=10, border=2).convert("L")
    q = cv2.resize(np.array(img), (px, px), interpolation=cv2.INTER_NEAREST)
    return (40 + q.astype(np.float32) * (170 / 255)).astype(np.uint8)  # printed label: no pure white or black


def face(code: str, side: str, k: int, seal: str, box: str) -> bytes:
    """One photo of one face of the box at checkpoint k (texture fixed per box, small pose and light change per k)."""
    rng = np.random.default_rng(int(hashlib.sha1(f"{code}:{side}".encode()).hexdigest()[:8], 16))
    h, w = 720, 960
    img = np.full((h, w), 178, np.uint8)
    img = cv2.add(img, rng.integers(0, 22, (h, w), dtype=np.uint8))
    cv2.rectangle(img, (60, 50), (w - 60, h - 50), 95, 4)
    if side == "top":
        cv2.line(img, (60, h // 2), (w - 60, h // 2), 120, 3)  # lid seam
        img[h // 2 - 130:h // 2 + 130, w // 2 - 130:w // 2 + 130] = _qr(seal, 260)
    elif side == "seal":
        img[120:600, 240:720] = _qr(seal, 480)
    else:  # front: box sticker and journey code
        img[150:450, 120:420] = _qr(box, 300)
        img[180:420, 560:800] = _qr(code, 240)
    j = np.random.default_rng(k * 7 + len(side))
    m = np.float32([[1, 0, j.uniform(-3, 3)], [0, 1, j.uniform(-3, 3)]])
    img = cv2.warpAffine(img, m, (w, h), borderMode=cv2.BORDER_REPLICATE)
    img = cv2.convertScaleAbs(img, alpha=j.uniform(0.96, 1.04), beta=j.uniform(-4, 4))
    _ok, buf = cv2.imencode(".jpg", cv2.cvtColor(img, cv2.COLOR_GRAY2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
    return buf.tobytes()


def checkpoint_request(p: dict, k: int, t0: datetime):
    """(files, metadata) for checkpoint k of parcel p, as the capture app sends them."""
    e = entries(p, k)
    seal = next(sid for layer, sid, _ in e["seals"] if layer.startswith("L1"))
    t = t0 + timedelta(hours=6 * k)
    files, hashes, meta_ph = [], {}, {}
    for side in ("top", "front", "seal"):
        b = face(p["code"], side, k, seal, e["seal_qr"])
        files.append(("files", (f"{side}.jpg", b, "image/jpeg")))
        hashes[f"{side}.jpg"] = hashlib.sha256(b).hexdigest()
        meta_ph[f"{side}.jpg"] = {"captured_at": t.isoformat(), "lat": None, "lon": None}
    weighed = e["weights"] is not None
    meta = {
        "journey_code": p["code"], "cp_index": k, "ts_utc": t.isoformat(),
        "weights_g": e["weights"] or [], "scale_id": "KITCHEN-1" if weighed else None,
        "scale_status": "MANUAL" if weighed else "NOT_WEIGHED",
        "seal_qr": e["seal_qr"], "serial": e["serial"], "imei": None, "identifier_source": "scanned",
        "glare_reported": False, "device_id": "TEST-KIT-RUNNER",
        "seals": [{"layer": layer, "seal_id_read": sid, "state": st} for layer, sid, st in e["seals"]],
        "client_hashes": hashes, "photo_meta": meta_ph,
    }
    return files, meta


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--server", default="http://127.0.0.1:8000")
    ap.add_argument("--token", default="test123")
    a = ap.parse_args()

    import httpx

    hdr = {"X-Device-Token": a.token}
    with httpx.Client(base_url=a.server, timeout=60) as c:
        try:
            r = c.get("/me", headers=hdr)
        except httpx.ConnectError:
            print(f"Cannot reach the capture server at {a.server}. Start it first: python -m trinetra_link.cli serve")
            return 1
        if r.status_code != 200:
            print(f"The server refused the token ({r.status_code}: {r.text}). Start it with "
                  f'$env:DEVICE_INGEST_TOKEN = "{a.token}" and no operators file.')
            return 1
        t0 = datetime.now(IST).replace(microsecond=0) - timedelta(days=2)
        for p in PARCELS:
            print(f"\n{p['code']}  ({p['title']})")
            c.post("/journeys", json={"journey_code": p["code"]}, headers=hdr)
            for k in range(1, 6):
                files, meta = checkpoint_request(p, k, t0)
                r = c.post(f"/journeys/{p['code']}/checkpoints/{k}", files=files,
                           data={"data": json.dumps(meta)}, headers=hdr)
                if r.status_code == 400 and "already been recorded" in r.text:
                    print(f"  CP{k}: {p['code']} already has captures from an earlier run, so this run would mix "
                          "old and new data. Stop the server, move Real_Inputs and data\\trinetra_store.sqlite "
                          "aside, start the server again and rerun this script.")
                    return 1
                if r.status_code != 201:
                    print(f"  CP{k}: refused ({r.status_code}): {r.text[:300]}")
                    return 1
                d = r.json()
                cp = d["checkpoint"]
                w = ", ".join(f"{x:g}" for x in cp["weights_g"]) or "not weighed"
                print(f"  CP{k}: accepted  q={d['quality_report']['q_k']}  weight: {w}  "
                      f"photo ID check: {cp.get('photo_id_check')}")
                for warn in d.get("warnings") or []:
                    print(f"        warning: {warn}")
            print(f"  expected verdict: {p['verdict']}")
    # The console reads the journey folders the server wrote (Real_Inputs); analyse them the same way here.
    print("\nVerdicts (what the console shows when you press Analyze journey):")
    try:
        from trinetra_link.console import app as console
        found = {j["code"]: j["id"] for j in console.list_journeys() if j["group"] == "real"}
        ok = 0
        for p in PARCELS:
            if p["code"] not in found:
                print(f"  {p['code']}: folder not found here (is the server writing to another Real_Inputs folder?)")
                continue
            got = console.analyze(found[p["code"]])["verdict"]
            match = got["label"] == p["expected"]
            ok += match
            print(f"  {p['code']}: {got['title']}  ->  {'MATCH' if match else 'DIFFERS, expected ' + p['verdict']}")
        print(f"  {ok}/{len(PARCELS)} parcels gave the expected verdict")
    except Exception as exc:  # the console check is a convenience; the captures are already stored
        print(f"  could not analyse here ({exc}); open the console instead")
    print("\nRefresh the console (http://127.0.0.1:8600) to see the three journeys.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
