from __future__ import annotations

from typing import Tuple


from trinetra_link.topology import STAGE_LABELS

# Normative operational policy. Stage meanings follow the protocol (v3.0, see trinetra_link/topology.py):
#   S1 forward transit (CP1 origin hub -> CP2 warehouse)
#   S2 last mile (CP2 warehouse -> CP3 delivery handover; the delivery agent)
#   S3 customer custody (CP3 delivery handover -> CP4 return pickup)
#   S4 reverse transit (CP4 return pickup -> CP5 return hub)
_POLICY = {
    "ATTR_CONFIRMED_LEGITIMATE": (
        "DEC_REFUND",
        "Physical integrity confirmed at every trusted checkpoint. Approve the claim.",
    ),
    "ATTR_STAGE_FORWARD_TRANSIT": (
        "DEC_INVESTIGATE_FORWARD_CARRIER",
        "Change isolated to forward transit (CP1 to CP2). Open an audit with the origin hub and the line-haul carrier.",
    ),
    "ATTR_STAGE_LAST_MILE": (
        "DEC_INVESTIGATE_DELIVERY_AGENT",
        "Change isolated to the last mile (CP2 to CP3). Audit the delivery run; do not penalise the customer.",
    ),
    "ATTR_STAGE_CONSUMER_CUSTODY": (
        "DEC_REVIEW_CUSTOMER_CLAIM",
        "Change isolated to customer custody (CP3 to CP4). Refer to a human reviewer before any action on the claim.",
    ),
    "ATTR_STAGE_REVERSE_TRANSIT": (
        "DEC_INVESTIGATE_REVERSE_CARRIER",
        "Change isolated to reverse transit (CP4 to CP5). File a claim against the reverse carrier; do not penalise the customer.",
    ),
    "ATTR_ABSTAIN_DEGRADED": (
        "DEC_ESCALATE_MANUAL",
        "Evidence at a bounding checkpoint is degraded or missing. Escalate to a human investigator.",
    ),
    "ATTR_ABSTAIN_INDISTINGUISHABLE": (
        "DEC_ESCALATE_MANUAL",
        "Trusted evidence cannot separate the candidate stages. Escalate for manual custody reconciliation.",
    ),
}

_ALIASES = {
    "LEGITIMATE": "ATTR_CONFIRMED_LEGITIMATE",
    **{f"STAGE({k})": lab for k, lab in STAGE_LABELS.items()},
    **{f"ATTR_STAGE({k})": lab for k, lab in STAGE_LABELS.items()},
    "ABSTAIN_DEGRADED": "ATTR_ABSTAIN_DEGRADED",
    "ABSTAIN_INDISTINGUISHABLE": "ATTR_ABSTAIN_INDISTINGUISHABLE",
}


def map_attribution_to_decision(label: str, confidence: float = 1.0) -> Tuple[str, str]:
    """
    Map an attribution label to (decision_code, explanation).
    Kept separate from the attribution algorithms; accepts canonical ATTR_* labels and their short aliases.
    No decision penalises a person automatically: customer-custody findings go to human review.
    """
    lbl = label.strip()
    canonical = _ALIASES.get(lbl, lbl)
    if canonical in _POLICY:
        return _POLICY[canonical]
    return (
        "DEC_HOLD",
        f"Unrecognized attribution label '{label}'. Place journey on investigative hold.",
    )
