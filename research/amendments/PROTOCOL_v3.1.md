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
   evidence chain. It is a flag for review; attribution does not use it.
6. **Quality gate unchanged.** A doorstep checkpoint has no weight, so its trust rests on its photos. If they fail
   the gate, the checkpoint is untrusted and the method abstains rather than guess.

## 5. Results (simulation, 1,072 journeys, 860 test)

See `_project_docs/paper/v31_results/`. Parameters were refit on the calibration split with the changed method.

## 6. Known limits

- The simulator draws the item serial on the box's label face. Under the field mask the serial field is removed at
  CP2 and CP3, but the rendered label still shows it, so a serial swap can leak into the photo comparison at those
  checkpoints. The effect is limited to journeys whose swapped item carries a new serial.
- The delivery agent records the checkpoint that closes his own stage. The photo check, the location check and the
  next independent checkpoint limit what he can hide; a fully forged CP3 (original seal reproduced) is not detected
  at CP3 and surfaces at CP4, where the method cannot separate S2 from S3.
