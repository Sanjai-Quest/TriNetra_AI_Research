# input3_Abstain_Degraded_Middle_Stop

**Product:** Smartwatch
**Journey code:** DEMO-WATCH-0003
**Expected output:** `ATTR_ABSTAIN_DEGRADED`

## Story
A smartwatch (62 g + 75 g packaging) is delivered fine. The return pickup (CP4) happens at night: the photos are dark and blurred, and there is no scale at the door. At the return hub (CP5) the watch is missing. It could have been taken by the customer or by the return courier.

## What was recorded
| Checkpoint | Weight readings (g) | Note |
|---|---|---|
| CP1 Origin hub (packing) | 136.69, 136.82, 136.65 | - |
| CP2 Warehouse (carrier sorting hub) | 136.70, 137.29, 137.01 | - |
| CP3 Delivery to customer | scale ERROR | - |
| CP4 Return pickup from customer | scale ERROR | Night pickup: photos dark and blurred |
| CP5 Return hub | 95.05, 94.86, 94.47 | Box seal ID differs; item tag missing |

## Run it
From the TriNetraAI project folder (virtual environment active):
```
python TriNetra_Demo_Inputs/run_demo_input.py TriNetra_Demo_Inputs/input3_Abstain_Degraded_Middle_Stop
```

All images and readings in this folder are SIMULATED for demonstration.
