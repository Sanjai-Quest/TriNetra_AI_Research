# input3_Abstain_Degraded_Middle_Stop

**Product:** Smartwatch
**Journey code:** DEMO-WATCH-0003
**Expected output:** `ATTR_ABSTAIN_DEGRADED`

## Story
A smartwatch (62 g + 75 g packaging) is delivered fine. The return pickup (CP4) happens at night: the scale shows ERROR and the photos are dark and blurred. At the return hub (CP5) the watch is missing. It could have been taken by the customer or by the return courier.

## What was recorded
| Checkpoint | Weight readings (g) | Note |
|---|---|---|
| CP1 Origin hub (seller dispatch) | 136.69, 136.82, 136.65 | - |
| CP2 Warehouse (carrier sorting hub) | 136.70, 137.29, 137.01 | - |
| CP3 Delivery to customer | 135.71, 136.42, 136.00 | - |
| CP4 Return pickup from customer | scale ERROR | Night pickup: scale showed ERROR, photos dark and blurred |
| CP5 Return hub | 95.31, 95.04, 95.49 | Box seal ID differs; item tag missing |

## Run it
From the TriNetraAI project folder (virtual environment active):
```
python TriNetra_Demo_Inputs/run_demo_input.py TriNetra_Demo_Inputs/input3_Abstain_Degraded_Middle_Stop
```

All images and readings in this folder are SIMULATED for demonstration.
