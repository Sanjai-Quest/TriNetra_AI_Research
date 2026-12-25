# input4_Abstain_No_Reference

**Product:** Running Shoes
**Journey code:** DEMO-SHOES-0004
**Expected output:** `ATTR_ABSTAIN_DEGRADED`

## Story
A pair of running shoes (900 g + 75 g packaging). The seller's dispatch record (CP1) is useless: the scale errored and the photos are dark and blurred. Later checkpoints are fine and the return hub finds one shoe missing, but there is no trustworthy reference to compare against.

## What was recorded
| Checkpoint | Weight readings (g) | Note |
|---|---|---|
| CP1 Origin hub (seller dispatch) | scale ERROR | Seller packed in a dark store room: scale ERROR, photos dark and blurred |
| CP2 Warehouse (carrier sorting hub) | 974.73, 974.55, 975.27 | - |
| CP3 Delivery to customer | 974.58, 975.32, 974.79 | - |
| CP4 Return pickup from customer | 973.39, 975.20, 976.05 | - |
| CP5 Return hub | 655.47, 655.05, 655.00 | One shoe missing (320 g lighter) |

## Run it
From the TriNetraAI project folder (virtual environment active):
```
python TriNetra_Demo_Inputs/run_demo_input.py TriNetra_Demo_Inputs/input4_Abstain_No_Reference
```

All images and readings in this folder are SIMULATED for demonstration.
