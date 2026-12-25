# TriNetra Protocol v3.1: what each checkpoint can observe

| Field | Value |
|---|---|
| Amends | `research/amendments/PROTOCOL_v3.0.md` (topology, stages, cells and labels unchanged) |
| Version | 3.1.0 |
| Date | 2026-12-25 |
| Physical study data collected before this version | None. Test-kit parcels are capture checks, not study data. |
| Simulated results | Rerun under this version (Section 5). v3.0 numbers are superseded. |

## 1. Why

Version 3.0 assumed every checkpoint records every modality. Two of those assumptions do not hold in the field:

1. **Doorstep weighing.** A delivery or pickup agent does dozens of stops a day and carries no scale. Sorting hubs, by
   contrast, weigh every parcel on the line because carriers bill by weight.
2. **Seeing inside a closed box.** At the warehouse and at the delivery handover the box is closed. Nobody there can
   read the item tag or the item's serial without opening it.

Taking these as given exposed further problems in the method, fixed below.

## 2. Physical model

The shipped unit is the box itself.

| Layer | What | Where it is seen |
|---|---|---|
| L1 courier seal | Seal across the box opening. Forward seal applied at CP1; the customer cuts it. Return seal applied by the pickup agent at CP4. | Outside |
| L2 box sticker | ID sticker on the side of the box; also the box ID (`seal_qr`). Stays on when the box is opened. | Outside |
| L3 item tag, serial, IMEI | On the item | Inside |

## 3. Capture plan (`CAPTURE_PLAN` in `trinetra_link/topology.py`)

| Checkpoint | Photos | Weight | L1 | L2 | L3, serial |
|---|---|---|---|---|---|
| CP1 Origin hub (packing) | yes | hub scale | forward seal applied | yes | yes |
| CP2 Warehouse | yes | hub scale | forward seal | yes | no |
| CP3 Delivery | yes | no | forward seal | yes | no (yes for open-box delivery) |
| CP4 Return pickup | yes | no | return seal applied | yes | yes (return check) |
| CP5 Return hub | yes | hub scale | return seal | yes | yes (inspection) |

The field mask of the simulation study (`sim/study.py: field_mask`) applies exactly this plan; the full mask keeps
every modality at every checkpoint as an upper bound.

## 4. Method changes

1. **Unknown, not missing.** A serial, IMEI or box ID that the checkpoint's plan does not record is not compared
   there (`reconcile/identity.py`). Before this fix a closed-box checkpoint produced "serial missing", which the
   pipeline read as an anomaly at CP2.
2. **Seal-face reference.** The faces that show the courier seal (TOP, SEAL close-up) change legitimately when the
   return seal goes on at CP4. CP4 does not compare those faces; CP5 compares them with CP4. Other faces keep CP1.
   A hub that logs a seal replacement moves the seal-face reference in the same way (`reconcile/visual.py`).
3. **Who may excuse a change.** Only a hub may log a seal replacement or added packaging (tare). A doorstep claim is
   ignored, because the agent would be excusing a change in the stage the next comparison checks
   (`reconcile/seals.py`, `eval/pipeline.py`).
4. **Weighing rule.** An automatic scale (`OK`/`SETTLED`) needs one settled reading; a reading typed off a display
   (`MANUAL`) needs three. `NOT_WEIGHED` marks a checkpoint with no scale and raises no quality note.
5. **Photo check of typed IDs.** The capture server decodes the QR codes in the photos and compares them with the
   seal and sticker IDs entered. A contradiction is flagged (`photo_id_check = "conflict: ..."`) and sealed into the
   evidence chain.
6. **Photo contradiction counts.** If the photos contradict a typed seal or sticker ID, the checkpoint's IDs are
   treated as not matching the reference (a seal change), so a typed-in original ID cannot hide a new seal.
7. **Customer co-signature.** A journey may carry a customer handover code (only its hash is stored). At CP3 and CP4
   the customer types it on the agent's phone after seeing the record; the result (`confirmed`, `wrong code`,
   `not given`) is sealed into the chain. An S3 verdict with an unsigned CP4 tells the reviewer to confirm with the
   customer before any penalty.
8. **Delivery disputes.** A journey that ends at CP3 (no return) or is still under way is analysed up to its last
   checkpoint, from CP3 on (`k_max`). "No change up to CP3" means the box was handed over sealed and unchanged.
9. **Quality gate unchanged.** A doorstep checkpoint has no weight, so its trust rests on its photos. If they fail
   the gate, the checkpoint is untrusted and the method abstains rather than guess.

## 5. Results (simulation, 1,072 journeys, 860 test)

Files: `results/sim_v31/` (`methods_full.json`, `methods_field.json`, `ablations_*.json`, prediction CSVs,
`fit_params.json`). Parameters were refit on the calibration split with the v3.1 method: local photo score
theta = 0.70, gamma = 0.08 (v3.0: 0.90, 0.04); global score unchanged (0.50, 0.70). The console and the demo runner
use the new values. The sensitivity sweeps were not rerun and still describe v3.0.

| Method | Stage accuracy, full mask | Customer mis-blame, full | Stage accuracy, field mask | Customer mis-blame, field |
|---|---|---|---|---|
| TriNetra-Link, Algorithm 1 | 92.3% [90.3, 94.2] | 0.65% | 88.0% [85.6, 90.3] | 1.03% |
| TriNetra-Link, Bayesian | 67.5% | 0.00% | 62.1% | 0.00% |
| Algorithm 1, global photo score | 84.4% | 1.55% | 81.1% | 2.07% |
| B1 return hub only | 42.5% | 49.4% | 42.5% | 49.4% |
| B2 endpoints | 45.1% | 51.3% | 45.1% | 51.3% |
| B3 detection = origin | 69.5% | 11.1% | 64.6% | 11.9% |
| B5 legacy rules | 61.5% | 7.0% | 50.7% | 18.4% |

The field mask is the realistic condition. Under it, of 90 last-mile thefts Algorithm 1 named the delivery agent in
65, abstained in 16 and blamed the customer in 6; of 90 customer swaps it named the customer in 60, abstained in 19
and blamed the return courier in 7 (CP4 has no scale, so a weight-only change first shows at CP5). Removing the photo
comparison under the field mask drops stage accuracy to 50.1%: at the doorstep the photos carry most of the evidence.

## 6. Known limits and residual loopholes

- **Forged handover.** The delivery agent records CP3, the checkpoint that closes his own stage. If he reproduces the
  original seal ID and the box looks unchanged (the simulator's "cloned" seal action), CP3 reads intact and the change
  first shows at CP4, which Algorithm 1 attributes to the customer. The customer handover code (Section 4) is the
  countermeasure: an S3 verdict whose CP4 record the customer did not co-sign is sent for confirmation before any
  penalty. The simulation does not model the code, so the 6 cases above are counted as errors.
- **Deliberately bad doorstep photos.** An agent can take blurred photos so that his checkpoint is untrusted. The
  method then abstains (no one is blamed), the record names the operator, and the app asks for a retake.
- **Serial in the rendered label.** The simulator draws the item serial on the box's label face. Under the field mask
  the serial field is removed at CP2 and CP3, but the rendered label still shows it, so a serial swap can leak into
  the photo comparison there.
- **Physical staging kit.** `scripts/make_staging_kit.py` and `docs/staging_SOP.md` describe the v2.6 design and are
  disabled; they must be rewritten before a physical study is staged.
