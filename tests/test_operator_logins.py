"""Operator logins: each role records only its own checkpoints, the operator ID comes from the login, and photos
taken away from the checkpoint's site are flagged and sealed into the record."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from trinetra_link.config import REPO_ROOT
from trinetra_link.integrity.chain import verify_chain

DEMO = REPO_ROOT / "TriNetra_Demo_Inputs" / "input1_Legitimate"
HUB = (12.9000, 80.1000)
DOOR = (12.9600, 80.1600)
TOKENS = {"hub": "tok-hub-1", "wh": "tok-wh-2", "agent": "tok-agent-3", "ret": "tok-ret-5"}


def _h(t):
    return hashlib.sha256(t.encode()).hexdigest()


@pytest.fixture
def client(tmp_path, monkeypatch):
    reg = {"operators": [
        {"operator_id": "HUB-01", "token_sha256": _h(TOKENS["hub"]), "roles": ["origin_hub_staff"],
         "site": {"lat": HUB[0], "lon": HUB[1], "radius_m": 300}},
        {"operator_id": "WH-02", "token_sha256": _h(TOKENS["wh"]), "roles": ["warehouse_staff"]},
        {"operator_id": "DA-03", "token_sha256": _h(TOKENS["agent"]), "roles": ["delivery_agent", "pickup_agent"]},
        {"operator_id": "RH-05", "token_sha256": _h(TOKENS["ret"]), "roles": ["return_hub_staff"]},
    ]}
    p = tmp_path / "operators.json"
    p.write_text(json.dumps(reg))
    monkeypatch.setenv("TRINETRA_OPERATORS_FILE", str(p))
    monkeypatch.setenv("TRINETRA_DB_PATH", str(tmp_path / "store.sqlite"))
    from trinetra_link.ingest.api import app
    return TestClient(app)


def _post(client, code, k, token, where, operator_id="FORM-SAYS-SOMEONE-ELSE"):
    src = json.loads((DEMO / "journey.json").read_text(encoding="utf-8"))["checkpoints"][min(k, 5) - 1]
    files, client_hashes, photo_meta = [], {}, {}
    now = datetime.now(timezone(timedelta(hours=5, minutes=30))).isoformat()
    for im in src["images"]:
        b = (DEMO / im["path"]).read_bytes()
        name = {"TOP": "top", "LABEL": "front", "SEAL": "seal"}[im["side"]] + ".jpg"
        files.append(("files", (name, b, "image/jpeg")))
        client_hashes[name] = hashlib.sha256(b).hexdigest()
        photo_meta[name] = {"captured_at": now, "lat": where[0], "lon": where[1], "accuracy_m": 8}
    meta = {kk: src[kk] for kk in ("weights_g", "scale_status", "seal_qr", "serial", "imei", "identifier_source",
                                   "glare_reported", "seals", "ts_utc")}
    meta.update(scale_id="SCALE-T", client_hashes=client_hashes, photo_meta=photo_meta, device_id="D",
                operator_id=operator_id)
    return client.post(f"/journeys/{code}/checkpoints/{k}", files=files, data={"data": json.dumps(meta)},
                       headers={"X-Device-Token": token})


def test_unknown_login_is_refused(client):
    assert _post(client, "JRN-OP-0", 1, "not-a-token", HUB).status_code == 401


def test_roles_record_only_their_own_checkpoints_and_the_login_names_the_operator(client):
    code = "JRN-OP-1"
    client.post("/journeys", json={"journey_code": code, "metadata": {"delivery_lat": DOOR[0], "delivery_lon": DOOR[1]}},
                headers={"X-Device-Token": TOKENS["hub"]})
    assert _post(client, code, 1, TOKENS["agent"], HUB).status_code == 403   # a delivery agent cannot make a CP1
    r1 = _post(client, code, 1, TOKENS["hub"], HUB)
    assert r1.status_code == 201, r1.text
    cp1 = r1.json()["checkpoint"]
    assert cp1["operator_id"] == "HUB-01" and cp1["operator_role"] == "origin_hub_staff"
    assert cp1["location_check"] == "ok"
    assert _post(client, code, 2, TOKENS["hub"], HUB).status_code == 403     # hub staff cannot make the warehouse record
    assert _post(client, code, 2, TOKENS["wh"], HUB).json()["checkpoint"]["location_check"] == "unknown"  # no site on file
    r3 = _post(client, code, 3, TOKENS["agent"], (13.10, 80.30))             # handover ~22 km from the address
    assert r3.status_code == 201
    assert r3.json()["checkpoint"]["location_check"].startswith("outside:")
    assert any("from this checkpoint's site" in w for w in r3.json()["warnings"])
    assert _post(client, code, 4, TOKENS["agent"], DOOR).json()["checkpoint"]["location_check"] == "ok"
    assert _post(client, code, 5, TOKENS["agent"], HUB).status_code == 403   # the agent cannot close the journey
    assert _post(client, code, 5, TOKENS["ret"], HUB).status_code == 201


def test_role_and_location_are_sealed(client, tmp_path):
    code = "JRN-OP-2"
    client.post("/journeys", json={"journey_code": code, "metadata": {"delivery_lat": DOOR[0], "delivery_lon": DOOR[1]}},
                headers={"X-Device-Token": TOKENS["hub"]})
    for k, tok, where in ((1, "hub", HUB), (2, "wh", HUB), (3, "agent", DOOR)):
        assert _post(client, code, k, TOKENS[tok], where).status_code == 201
    from trinetra_link.store.database import Store
    cps = Store(str(tmp_path / "store.sqlite")).list_checkpoints(code)
    assert verify_chain(cps)["status"] == "intact"
    forged = [c.model_copy(update={"operator_id": "HUB-01"}) if c.cp_index == 3 else c for c in cps]
    assert verify_chain(forged)["status"] == "broken"


def test_me_lists_the_checkpoints_a_login_may_record(client):
    me = client.get("/me", headers={"X-Device-Token": TOKENS["agent"]}).json()
    assert me["mode"] == "operator" and me["operator_id"] == "DA-03"
    assert [c["k"] for c in me["checkpoints"] if c["allowed"]] == [3, 4]
    assert client.get("/me", headers={"X-Device-Token": "nope"}).status_code == 401


def test_installable_app_files_are_served(client):
    m = client.get("/manifest.webmanifest")
    assert m.status_code == 200 and m.json()["display"] == "standalone"
    sw = client.get("/sw.js")
    assert sw.status_code == 200 and "trinetra-shell" in sw.text
    assert client.get("/icons/icon-192.png").headers["content-type"] == "image/png"
    assert client.get("/icons/../api.py").status_code == 404
