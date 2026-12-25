# input2_Stage_Fault_Return_Courier

**Product:** Smartphone
**Journey code:** DEMO-PHONE-0002
**Expected output:** `ATTR_STAGE_REVERSE_TRANSIT`

## Story
A smartphone (220 g + 75 g packaging) is delivered and returned by the customer intact. Between the return pickup (CP4) and the return hub (CP5) the box is opened, the phone is swapped for a lighter dummy and the return flyer is re-sealed. The return hub sees 85 g missing.

## What was recorded
| Checkpoint | Weight readings (g) | Note |
|---|---|---|
| CP1 Origin hub (seller dispatch) | 295.72, 294.71, 294.57 | - |
| CP2 Warehouse (carrier sorting hub) | 295.57, 294.96, 294.97 | - |
| CP3 Delivery to customer | 294.98, 295.46, 296.27 | - |
| CP4 Return pickup from customer | 295.41, 294.27, 295.23 | - |
| CP5 Return hub | 209.94, 210.15, 210.00 | Return flyer seal ID differs; item tag missing; box re-taped |

## Run it
From the TriNetraAI project folder (virtual environment active):
```
python TriNetra_Demo_Inputs/run_demo_input.py TriNetra_Demo_Inputs/input2_Stage_Fault_Return_Courier
```

All images and readings in this folder are SIMULATED for demonstration.
