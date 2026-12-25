# input2_Stage_Fault_Return_Courier

**Product:** Smartphone
**Journey code:** DEMO-PHONE-0002
**Expected output:** `ATTR_STAGE_REVERSE_TRANSIT`

## Story
A smartphone (220 g + 75 g packaging) is delivered and returned by the customer intact. Between the return pickup (CP4) and the return hub (CP5) the box is opened, the phone is swapped for a lighter dummy and the box is closed with a different return seal. The return hub sees 85 g missing.

## What was recorded
| Checkpoint | Weight readings (g) | Note |
|---|---|---|
| CP1 Origin hub (packing) | 295.72, 294.71, 294.57 | - |
| CP2 Warehouse (carrier sorting hub) | 295.57, 294.96, 294.97 | - |
| CP3 Delivery to customer | scale ERROR | - |
| CP4 Return pickup from customer | scale ERROR | - |
| CP5 Return hub | 209.56, 209.75, 210.24 | Return seal ID differs; item tag missing; box re-taped |

## Run it
From the TriNetraAI project folder (virtual environment active):
```
python TriNetra_Demo_Inputs/run_demo_input.py TriNetra_Demo_Inputs/input2_Stage_Fault_Return_Courier
```

All images and readings in this folder are SIMULATED for demonstration.
