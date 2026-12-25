# input6_Stage_Fault_Delivery_Agent

**Product:** Wireless Earbuds
**Journey code:** DEMO-EARBUD-0006
**Expected output:** `ATTR_STAGE_LAST_MILE`

## Story
Wireless earbuds (55 g + 75 g packaging) leave the warehouse intact. Before handing the parcel over, the delivery agent cuts the courier seal, takes the earbuds case and closes the box with a seal of his own. The delivery-handover record (CP3) already shows a different courier seal on the lid, so the customer, who later reports the item missing, is not blamed. (No weight is taken at the door; the return hub later finds the box 32 g lighter.)

## What was recorded
| Checkpoint | Weight readings (g) | Note |
|---|---|---|
| CP1 Origin hub (packing) | 130.10, 130.65, 130.14 | - |
| CP2 Warehouse (carrier sorting hub) | 129.78, 129.74, 129.94 | - |
| CP3 Delivery to customer | scale ERROR | Courier seal ID differs at handover |
| CP4 Return pickup from customer | scale ERROR | - |
| CP5 Return hub | 97.75, 98.17, 98.17 | - |

## Run it
From the TriNetraAI project folder (virtual environment active):
```
python TriNetra_Demo_Inputs/run_demo_input.py TriNetra_Demo_Inputs/input6_Stage_Fault_Delivery_Agent
```

All images and readings in this folder are SIMULATED for demonstration.
