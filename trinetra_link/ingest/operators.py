"""Operator logins for capture: each operator has a token, one or more roles, and optionally a site.

The registry is a JSON file named by the TRINETRA_OPERATORS_FILE environment variable:

    {"operators": [
        {"operator_id": "WH-CHN-07", "token_sha256": "<sha256 of the token>", "roles": ["warehouse_staff"],
         "site": {"lat": 13.0827, "lon": 80.2707, "radius_m": 300}},
        {"operator_id": "DA-0042", "token_sha256": "...", "roles": ["delivery_agent", "pickup_agent"]}
    ]}

Only token hashes are stored. A role may record only its own checkpoints (trinetra_link.topology.ROLES):
hub staff at CP1, CP2 and CP5, the delivery agent at CP3 and the pickup agent at CP4. The operator ID that goes
into the sealed record comes from the login, never from the capture form.

Location check: a hub operator's photos are compared with the operator's site; a doorstep checkpoint's photos are
compared with the delivery location stored on the journey (metadata "delivery_lat" / "delivery_lon"). A photo
taken outside the allowed radius is flagged, not rejected, and the result is sealed into the record.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import math
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from trinetra_link.topology import DOORSTEP_CPS, ROLES

DOORSTEP_RADIUS_M = 300.0


@dataclass
class Operator:
    operator_id: str
    roles: List[str]
    site: Optional[Dict[str, float]] = None
    token_sha256: str = field(default="", repr=False)

    def may_record(self, k: int) -> bool:
        return ROLES.get(k) in self.roles


def registry_path() -> Optional[Path]:
    p = os.getenv("TRINETRA_OPERATORS_FILE", "").strip()
    return Path(p) if p else None


def load_operators(path: Optional[Path] = None) -> List[Operator]:
    path = path or registry_path()
    if not path or not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return [Operator(operator_id=o["operator_id"], roles=list(o.get("roles", [])), site=o.get("site"),
                     token_sha256=o["token_sha256"].lower()) for o in data.get("operators", [])]


def authenticate(token: Optional[str], operators: List[Operator]) -> Optional[Operator]:
    if not token:
        return None
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    for op in operators:
        if hmac.compare_digest(digest, op.token_sha256):
            return op
    return None


def _distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def location_check(op: Operator, k: int, journey_meta: Dict[str, Any], photo_points: List[tuple]) -> str:
    """'ok', 'outside:<metres>m', or 'unknown' (no reference site or no photo location)."""
    if k in DOORSTEP_CPS:
        lat, lon = journey_meta.get("delivery_lat"), journey_meta.get("delivery_lon")
        radius = float(journey_meta.get("delivery_radius_m", DOORSTEP_RADIUS_M))
    else:
        site = op.site or {}
        lat, lon, radius = site.get("lat"), site.get("lon"), float(site.get("radius_m", 300.0))
    pts = [(a, b) for a, b in photo_points if a is not None and b is not None]
    if lat is None or lon is None or not pts:
        return "unknown"
    worst = max(_distance_m(float(lat), float(lon), a, b) for a, b in pts)
    return "ok" if worst <= radius else f"outside:{worst:.0f}m"


def add_operator(path: Path, operator_id: str, roles: List[str], site: Optional[Dict[str, float]] = None) -> str:
    """Add an operator to the registry and return the new login token (shown once; only its hash is stored)."""
    import secrets

    bad = [r for r in roles if r not in ROLES.values()]
    if bad:
        raise ValueError(f"unknown role(s) {bad}; choose from {sorted(set(ROLES.values()))}")
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"operators": []}
    if any(o["operator_id"] == operator_id for o in data["operators"]):
        raise ValueError(f"operator {operator_id} already exists")
    token = secrets.token_urlsafe(24)
    entry: Dict[str, Any] = {"operator_id": operator_id, "token_sha256": hashlib.sha256(token.encode()).hexdigest(),
                             "roles": roles}
    if site:
        entry["site"] = site
    data["operators"].append(entry)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return token


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Add a capture operator and print their login token once.")
    ap.add_argument("registry", type=Path)
    ap.add_argument("--id", required=True)
    ap.add_argument("--role", action="append", required=True, help=f"one of {sorted(set(ROLES.values()))}; repeatable")
    ap.add_argument("--site", help="lat,lon,radius_m for hub roles")
    a = ap.parse_args()
    site = None
    if a.site:
        lat, lon, rad = (float(x) for x in a.site.split(","))
        site = {"lat": lat, "lon": lon, "radius_m": rad}
    print(add_operator(a.registry, a.id, a.role, site))
