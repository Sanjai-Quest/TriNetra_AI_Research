# TriNetra Protocol v3.0: Five-checkpoint custody design

| Field | Value |
|---|---|
| Supersedes | `research/reviewed_v2/preregistration_protocol_v2.5.md` and `research/amendments/AMENDMENT_v2.6.md` |
| Version | 3.0.0 |
| Date | 2026-12-25 |
| Physical study data collected before this version | None. No journey of the physical study has been staged. Two feasibility parcels were photographed and weighed for the paper; they are not study data. |
| Simulated results | All rerun under this version (Section 6). Results produced under v2.6 are superseded and must not be reported alongside v3.0 results. |

Commit this file and tag the commit `v3.0.0-protocol` before any physical journey is staged.

## 1. Why the design changed

Under v2.5 and v2.6 a journey had four checkpoints: origin hub, carrier facility, doorstep (delivery and return pickup recorded together), return hub. The stage before the doorstep observation therefore contained the delivery agent's last-mile leg and the customer's custody together. A delivery agent who swapped the item before handing it over produced an anomaly that the method attributed to "customer custody", and the customer mis-blame metric did not count it. The design could blame the customer for the fraud it is meant to protect the customer from.

Version 3.0 records the delivery handover and the return pickup as separate checkpoints and keeps the carrier's warehouse, so every party who holds the parcel has a stage of its own.

## 2. Topology

| Checkpoint | Place | Recorded by | Scale |
|---|---|---|---|
| CP1 | Origin hub (seller dispatch) | Origin hub staff | Fixed |
| CP2 | Warehouse (carrier sorting hub) | Warehouse staff | Fixed |
| CP3 | Delivery handover to the customer | Delivery agent | Portable, or none under the field mask |
| CP4 | Return pickup from the customer | Pickup agent | Portable, or none under the field mask |
| CP5 | Return hub | Return hub staff | Fixed |

| Stage | Between | Party |
|---|---|---|
| S1 forward transit | CP1 and CP2 | Origin hub and line-haul carrier |
| S2 last mile | CP2 and CP3 | Delivery agent |
| S3 customer custody | CP3 and CP4 | Customer |
| S4 reverse transit | CP4 and CP5 | Pickup agent and reverse carrier |

The single source of truth in code is `trinetra_link/topology.py`.

Seals: the forward flyer (L1_FWD) is recorded from CP1 to CP3 and opened by the customer; the return flyer (L1_RET) is applied at CP4 and recorded at CP4 and CP5; the box sticker (L2_BOX) and item tag (L3_ITEM) are recorded at every checkpoint. A permitted flyer replacement is logged at the warehouse, and the logged ID becomes the forward-flyer reference from then on.

## 3. Scenario cells (one protocol unit = 134 journeys)

| Cell | Count | Truth | What is staged |
|---|---|---|---|
| intact | 30 | LEG | Nothing |
| permitted_flyer | 12 | LEG | Flyer replaced and logged at the warehouse |
| forward_transit_damage | 14 | S1 | Carton impact before the warehouse, a few grams lost |
| warehouse_substitution | 14 | S1 | Item and every seal replaced with a decoy before the warehouse |
| last_mile_tamper | 14 | S2 | Delivery agent opens the parcel and swaps or removes the item before handover |
| customer_tamper | 14 | S3 | Customer replaces the item before the return pickup |
| reverse_transit_tamper | 12 | S4 | Theft or swap between the pickup and the return hub |
| degraded_evidence | 12 | DEG | Customer tamper with CP3 or CP4 unusable |
| ambiguous_evidence | 12 | IND | Customer tamper hidden by reported glare at every later checkpoint |

`last_mile_tamper` is new. It uses the same tamper profile as the customer and reverse-transit cells (weight-matched swaps, 2 to 15 g, 15 to 200 g; torn, replaced, cloned or subtle seals; a serial change half of the time), and a torn or replaced seal action also affects the forward flyer, which the agent has to open. `warehouse_substitution` is the v2.6 `doorstep_substitution` cell under its correct name: its decoy is present from the warehouse onward.

Calibration quotas per unit: intact 6, permitted_flyer 2, forward_transit_damage 3, warehouse_substitution 3, last_mile_tamper 3, customer_tamper 3, reverse_transit_tamper 2, degraded_evidence 2, ambiguous_evidence 3 (27 calibration, 107 test).

## 4. Ground truth

Unchanged rule (`trinetra_link/staging/determinability.py`): a staged change in S_k is determinable when CP1, CP k and CP k+1 are usable and no glare deliberately hides the defect; otherwise the truth is DEG or IND. Single-modality faults never change the truth.

## 5. Metrics

Customer mis-blame is the share of journeys whose truth is not S3 that a method attributes to S3. Because the delivery agent now has a stage of its own, a last-mile swap blamed on the customer counts as mis-blame. All other metrics are unchanged.

## 6. Simulation study

Main benchmark: 8 protocol units (1,072 journeys), 20 percent of each cell for calibration, seed 2026. Sensitivity sweeps: 2 units (268 journeys) per point for scale noise (0.5, 1, 2, 4 x nominal), nuisance rate (0, 1, 2, 4 x nominal) and pose displacement (0, 8, 16, 24 px), each evaluated with the parameters fitted on the main calibration split. The simulator draws every nuisance effect with the same probability at every checkpoint.

## 7. Physical study

The physical study keeps its v2.6 procedure (filmed staging log, 10-journey pilot, scale characterisation) with the topology above and one protocol unit of 134 journeys. The staging kit (`scripts/make_staging_kit.py`) must be regenerated for nine cells and five checkpoints before staging begins.
