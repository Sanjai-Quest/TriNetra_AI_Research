# input1_Legitimate

**Product:** Cotton Dress
**Journey code:** DEMO-DRESS-0001
**Expected output:** `ATTR_CONFIRMED_LEGITIMATE`

## Story
A customer orders a cotton dress (380 g + 75 g packaging), it does not fit, and they return it unopened. Every checkpoint has good photos, a stable scale and intact seals.

## What was recorded
| Checkpoint | Weight readings (g) | Note |
|---|---|---|
| CP1 Origin hub (packing) | 454.68, 454.19, 455.24 | - |
| CP2 Warehouse (carrier sorting hub) | 454.85, 454.18, 454.79 | - |
| CP3 Delivery to customer | scale ERROR | - |
| CP4 Return pickup from customer | scale ERROR | - |
| CP5 Return hub | 454.93, 455.65, 455.04 | - |

## Run it
From the TriNetraAI project folder (virtual environment active):
```
python TriNetra_Demo_Inputs/run_demo_input.py TriNetra_Demo_Inputs/input1_Legitimate
```

All images and readings in this folder are SIMULATED for demonstration.
