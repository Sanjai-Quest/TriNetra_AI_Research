"""Custody topology: the checkpoints of one journey and the stages between them (protocol v3.0).

Every module that needs to know how many checkpoints a journey has, what a stage is called, or
which stage is the customer's imports it from here, so the topology is defined in one place.

    CP1 origin hub --S1--> CP2 warehouse --S2--> CP3 delivery --S3--> CP4 return pickup --S4--> CP5 return hub
         forward line-haul        last mile          customer custody          reverse transit
"""

from __future__ import annotations

from typing import Dict, Tuple

K = 5  # checkpoints per journey

CHECKPOINTS: Dict[int, str] = {
    1: "Origin hub",
    2: "Warehouse",
    3: "Delivery to customer",
    4: "Return pickup",
    5: "Return hub",
}

# Who records each checkpoint (capture roles).
ROLES: Dict[int, str] = {
    1: "origin_hub_staff",
    2: "warehouse_staff",
    3: "delivery_agent",
    4: "pickup_agent",
    5: "return_hub_staff",
}

STAGE_LABELS: Dict[int, str] = {
    1: "ATTR_STAGE_FORWARD_TRANSIT",   # origin hub -> warehouse (line-haul)
    2: "ATTR_STAGE_LAST_MILE",         # warehouse -> delivery handover (delivery agent)
    3: "ATTR_STAGE_CONSUMER_CUSTODY",  # delivery handover -> return pickup (customer)
    4: "ATTR_STAGE_REVERSE_TRANSIT",   # return pickup -> return hub
}
STAGE_NAMES: Dict[int, str] = {1: "forward transit", 2: "last mile", 3: "customer custody", 4: "reverse transit"}
LABEL_TO_STAGE: Dict[str, int] = {v: k for k, v in STAGE_LABELS.items()}

CUSTOMER_STAGE = 3
CUSTOMER_LABEL = STAGE_LABELS[CUSTOMER_STAGE]

DELIVERY_CP = 3        # last checkpoint of the forward journey; the forward flyer is recorded up to here
PICKUP_CP = 4          # the return flyer is applied here and recorded from here on
HUB_CPS: Tuple[int, ...] = (1, 2, 5)    # checkpoints at a facility with a fixed scale
DOORSTEP_CPS: Tuple[int, ...] = (3, 4)  # checkpoints at the customer's door (no scale under the field mask)

LEGIT = "ATTR_CONFIRMED_LEGITIMATE"
ABSTAIN_DEGRADED = "ATTR_ABSTAIN_DEGRADED"
ABSTAIN_INDISTINGUISHABLE = "ATTR_ABSTAIN_INDISTINGUISHABLE"

ALL_CPS: Tuple[int, ...] = tuple(range(1, K + 1))
LATER_CPS: Tuple[int, ...] = tuple(range(2, K + 1))


def stage_label(k: int) -> str:
    return STAGE_LABELS.get(k, f"ATTR_STAGE_{k}")


def stage_bounds(k: int) -> Tuple[int, int]:
    """Checkpoints that bound stage S_k."""
    return k, k + 1
