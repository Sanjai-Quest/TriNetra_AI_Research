from __future__ import annotations

import numpy as np
from typing import Optional
from trinetra_link.schema.models import Attribution, CheckpointObservation, Journey
from trinetra_link.topology import CUSTOMER_LABEL, CUSTOMER_STAGE, K, LATER_CPS, STAGE_LABELS


def predict_b1_cp4(journey: Journey) -> Attribution:
    """
    Baseline B1: Current Practice Terminal Rule.
    Only evaluates the terminal destination checkpoint (the return hub, CP K; variable names keep "cp4").
    If CP4 exhibits weight anomaly, seal alteration, or scale error, flags tampering.
    Current industry practice: blame the returner (customer custody).
    If CP4 is clean, attributes ATTR_CONFIRMED_LEGITIMATE.
    """
    code = journey.journey_code
    cp4: Optional[CheckpointObservation] = None
    cp1: Optional[CheckpointObservation] = None

    for cp in journey.checkpoints:
        if cp.cp_index == K:
            cp4 = cp
        elif cp.cp_index == 1:
            cp1 = cp

    if cp4 is None:
        return Attribution(
            journey_code=code,
            label="ATTR_ABSTAIN_DEGRADED",
            rationale_text="Baseline B1: Terminal checkpoint CP4 is missing from journey telemetry.",
        )

    # Reference tare/nominal adjustment
    tare_delta = sum(cp.tare_delta_g for cp in journey.checkpoints if cp.permitted_packaging_change)

    # Check CP4 scale status
    if cp4.scale_status in ("ERROR", "UNSTABLE"):
        return Attribution(
            journey_code=code,
            label=CUSTOMER_LABEL,
            interval=[CUSTOMER_STAGE, CUSTOMER_STAGE + 1],
            rationale_text="Baseline B1: CP4 recorded scale error status; attributed to consumer custody (current practice).",
        )

    # Weight comparison vs CP1 or nominal
    # Missing weights give no weight evidence (not a 0 g reading)
    if cp4.weights_g and cp1 and cp1.weights_g:
        weight_diff = abs(float(np.mean(cp4.weights_g)) - float(np.mean(cp1.weights_g)) - tare_delta)
    else:
        weight_diff = 0.0
    is_weight_anomaly = weight_diff > 2.0

    # Seal comparison vs CP1
    is_seal_anomaly = False
    if cp1 and cp1.seal_qr and cp4.seal_qr:
        is_seal_anomaly = (cp1.seal_qr != cp4.seal_qr)

    if is_weight_anomaly or is_seal_anomaly:
        return Attribution(
            journey_code=code,
            label=CUSTOMER_LABEL,
            interval=[CUSTOMER_STAGE, CUSTOMER_STAGE + 1],
            rationale_text=(
                f"Baseline B1 (Current Practice): Terminal anomaly detected at CP4 (weight_diff={weight_diff:.2f}g, "
                f"seal_anomaly={is_seal_anomaly}). Attributed to consumer custody (blame returner)."
            ),
        )

    return Attribution(
        journey_code=code,
        label="ATTR_CONFIRMED_LEGITIMATE",
        interval=[1, K],
        rationale_text="Baseline B1: Terminal checkpoint CP4 matches baseline; classified as legitimate.",
    )
