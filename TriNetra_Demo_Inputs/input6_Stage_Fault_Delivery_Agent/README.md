# input6_Stage_Fault_Delivery_Agent

**Product:** Wireless Earbuds
**Journey code:** DEMO-EARBUD-0006
**Expected output:** `ATTR_STAGE_LAST_MILE`

## Story
Wireless earbuds (55 g + 75 g packaging) leave the warehouse intact. Before handing the parcel over, the delivery agent opens the flyer, takes the earbuds case and re-seals the flyer with a new seal. The delivery-handover record (CP3) already shows the parcel 32 g lighter with a different flyer seal, so the customer, who later reports the item missing, is not blamed.

## What was recorded
| Checkpoint | Weight readings (g) | Note |
|---|---|---|
| CP1 Origin hub (seller dispatch) | 130.10, 130.65, 130.14 | - |
| CP2 Warehouse (carrier sorting hub) | 129.78, 129.74, 129.94 | - |
| CP3 Delivery to customer | 97.76, 98.12, 96.94 | Forward flyer seal ID differs at handover; item tag missing |
| CP4 Return pickup from customer | 97.47, 97.45, 98.07 | - |
| CP5 Return hub | 98.51, 97.69, 98.21 | - |

## Run it
From the TriNetraAI project folder (virtual environment active):
```
python TriNetra_Demo_Inputs/run_demo_input.py TriNetra_Demo_Inputs/input6_Stage_Fault_Delivery_Agent
```

All images and readings in this folder are SIMULATED for demonstration.
