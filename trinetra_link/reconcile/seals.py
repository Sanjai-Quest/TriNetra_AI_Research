from __future__ import annotations

import re
from typing import Dict, Optional, Sequence

from trinetra_link.schema.models import CheckpointObservation
from trinetra_link.topology import HUB_CPS, PICKUP_CP


_FLYER_NOTE = re.compile(r"(?:flyer|seal) replaced.*?new seal\s+([A-Za-z0-9_\-]+)", re.IGNORECASE)


def _layer(cp: Optional[CheckpointObservation], layer: str):
    if not cp:
        return None
    return next((s for s in cp.seals if s.layer == layer), None)


def _logged_flyer_replacement(cp: CheckpointObservation) -> Optional[str]:
    """New forward seal ID if this checkpoint logged a permitted seal replacement and reads that ID.

    Only a hub may log one (CP2 in practice). A replacement logged at the doorstep would let the delivery
    agent, the person the next comparison checks, excuse a seal he broke himself, so it is ignored there.
    """
    if cp.cp_index not in HUB_CPS:
        return None
    m = _FLYER_NOTE.search(cp.carrier_log or "")
    obs = _layer(cp, "L1_FWD")
    if m and obs and obs.seal_id_read and obs.seal_id_read.strip() == m.group(1).strip():
        return m.group(1).strip()
    return None


def _compare(obs, ref: Optional[str]) -> str:
    if obs.state == "UNREADABLE":
        return "UNK"
    if obs.state in ("TORN", "MISSING"):
        return "ANOM"
    if not ref:
        return "INTACT"
    if not obs.seal_id_read:
        return "ANOM"
    return "INTACT" if obs.seal_id_read.strip() == ref.strip() else "ANOM"


def reconcile_seal_layers(
    checkpoints: Sequence[CheckpointObservation], target_cp_index: int
) -> Dict[str, str]:
    """
    Reconciles layered tamper-evident seals for a given checkpoint against references.

    Returns {layer_name: "INTACT" | "ANOM" | "UNK"} for each of:
    - L1_FWD: forward courier flyer seal, recorded from CP1 up to the delivery handover (CP3)
    - L1_RET: return courier flyer seal, applied at the return pickup (CP4) and recorded from there on
    - L2_BOX: box opening tamper sticker
    - L3_ITEM: numbered item tag / tie

    Rules:
      - L1_FWD at CP2..CP3: compared with the CP1 ID, unless an earlier or the current forward checkpoint
        logged a permitted replacement ("flyer replaced ... new seal <ID>") and reads that ID; from then on
        the logged ID is the reference.
      - L1_RET after the pickup: compared with the ID recorded at the pickup.
      - L2_BOX, L3_ITEM at CP2..CP5: compared with the CP1 IDs.
      - TORN or MISSING -> ANOM; a different ID -> ANOM; UNREADABLE -> UNK (never INTACT)
      - A layer not recorded at the checkpoint -> UNK
    """
    result: Dict[str, str] = {"L1_FWD": "UNK", "L1_RET": "UNK", "L2_BOX": "UNK", "L3_ITEM": "UNK"}
    cp_by_idx = {cp.cp_index: cp for cp in checkpoints}
    target_cp = cp_by_idx.get(target_cp_index)
    if not target_cp:
        return result
    cp1 = cp_by_idx.get(1)

    def ref_id(cp, layer):
        o = _layer(cp, layer)
        return o.seal_id_read if o and o.seal_id_read else None

    obs_by_layer = {s.layer: s for s in target_cp.seals}

    # L1_FWD: the reference follows logged, permitted replacements along the forward journey
    if "L1_FWD" in obs_by_layer:
        obs = obs_by_layer["L1_FWD"]
        if target_cp_index <= 1:
            result["L1_FWD"] = "INTACT" if obs.state not in ("TORN", "MISSING", "UNREADABLE") else _compare(obs, None)
        else:
            ref = ref_id(cp1, "L1_FWD")
            for j in range(2, target_cp_index):
                cp_j = cp_by_idx.get(j)
                new = _logged_flyer_replacement(cp_j) if cp_j else None
                if new:
                    ref = new
            if obs.state not in ("TORN", "MISSING", "UNREADABLE") and _logged_flyer_replacement(target_cp):
                result["L1_FWD"] = "INTACT"
            else:
                result["L1_FWD"] = _compare(obs, ref)

    # L1_RET: reference recorded at the pickup
    if "L1_RET" in obs_by_layer:
        obs = obs_by_layer["L1_RET"]
        if target_cp_index <= PICKUP_CP:
            result["L1_RET"] = _compare(obs, None)
        else:
            result["L1_RET"] = _compare(obs, ref_id(cp_by_idx.get(PICKUP_CP), "L1_RET"))

    for layer in ("L2_BOX", "L3_ITEM"):
        if layer in obs_by_layer:
            obs = obs_by_layer[layer]
            result[layer] = _compare(obs, ref_id(cp1, layer) if target_cp_index >= 2 else None)

    return result


def determine_breach_depth(checkpoints: Sequence[CheckpointObservation]) -> str:
    """
    Determines physical breach depth across all checkpoints in a journey.
    
    Returns one of:
      - "none": No layer breached or anomalous.
      - "L1_only": Only courier flyer seal breached (L2 box and L3 item intact).
      - "box_entered": Box opened/damaged (L2 or L3 breached, but not full replacement of all layers).
      - "full_substitution": All layers breached / replaced with decoy or different IDs.
    """
    anom_layers = set()
    all_observed_changed = False

    for cp in checkpoints:
        if cp.cp_index >= 2:
            res = reconcile_seal_layers(checkpoints, cp.cp_index)
            for layer, state in res.items():
                if state == "ANOM":
                    anom_layers.add(layer)
            
            # Check if all seals observed at this checkpoint are anomalous
            observed_layers = [s.layer for s in cp.seals]
            if observed_layers and all(res.get(ly) == "ANOM" for ly in observed_layers):
                if len(observed_layers) >= 2:
                    all_observed_changed = True

    l1_anom = ("L1_FWD" in anom_layers) or ("L1_RET" in anom_layers)
    l2_anom = "L2_BOX" in anom_layers
    l3_anom = "L3_ITEM" in anom_layers

    if (l1_anom and l2_anom and l3_anom) or all_observed_changed:
        return "full_substitution"
    if l2_anom or l3_anom:
        return "box_entered"
    if l1_anom:
        return "L1_only"
    return "none"
