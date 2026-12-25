# TriNetra-Link Capture on a phone

The capture app is an installable web app (PWA) served by the capture server. It has its own home-screen icon,
opens full screen like a native app, remembers the login and journey code, and opens even without a connection
(uploads still need the server). No app store and no Android build are needed.

## 1. Start the server on the laptop (Windows PowerShell)

```powershell
cd C:\Users\mitsu\TriNetra_AI_Research
.\.venv\Scripts\Activate.ps1
$env:DEVICE_INGEST_TOKEN = "test123"          # shared token, used only when no operator registry is set
python -m trinetra_link.cli serve             # http://0.0.0.0:8000
```

## 2. Connect the phone

**USB (recommended):** with USB debugging on,

```powershell
adb devices
adb reverse tcp:8000 tcp:8000
```

The phone now reaches the laptop at `http://localhost:8000`. Chrome treats `localhost` as secure, so the camera,
GPS and the install option all work without HTTPS.

**Wi-Fi:** `http://<laptop-ip>:8000` also opens the page, but Chrome blocks the camera, GPS and install on plain
`http` addresses other than localhost. Use USB, or put the server behind HTTPS.

## 3. Install the app

Open `http://localhost:8000` in Chrome on the phone and tap **Install app** (top right), or Chrome menu > **Add to
Home screen** > **Install**. Open TriNetra from the home screen from then on.

## 4. Personal logins (optional, recommended)

Without a registry, everyone uses the shared token and every checkpoint is open. With a registry, each worker has a
personal token, can record only the checkpoints of their role, and their ID is sealed into every record:

```powershell
python -m trinetra_link.ingest.operators operators.json --id HUB-01 --role origin_hub_staff --site 13.0827,80.2707,300
python -m trinetra_link.ingest.operators operators.json --id WH-01  --role warehouse_staff
python -m trinetra_link.ingest.operators operators.json --id DA-01  --role delivery_agent --role pickup_agent
python -m trinetra_link.ingest.operators operators.json --id RH-01  --role return_hub_staff
$env:TRINETRA_OPERATORS_FILE = "operators.json"
python -m trinetra_link.cli serve
```

Each command prints the worker's token once; only its hash is stored. In the app, the worker enters the token and
sees only their checkpoints (a delivery agent sees CP3 Delivery, a pickup agent CP4 Return pickup). Photos taken away from the
hub site or the delivery address are flagged in the record. To set a delivery address, create the journey with
metadata `{"delivery_lat": ..., "delivery_lon": ...}`.

| Role | Checkpoints |
|---|---|
| origin_hub_staff | CP1 Origin hub |
| warehouse_staff | CP2 Warehouse |
| delivery_agent | CP3 Delivery to customer |
| pickup_agent | CP4 Return pickup |
| return_hub_staff | CP5 Return hub |

## 5. What each checkpoint records

The app shows only what the person at that checkpoint can actually see or do (protocol v3.1, `CAPTURE_PLAN` in
`trinetra_link/topology.py`; the page reads it from `GET /capture-plan`).

| Checkpoint | Weight | Courier seal | Box sticker | Item tag, serial |
|---|---|---|---|---|
| CP1 Origin hub (packing) | hub scale | applied here | yes | yes (box is open) |
| CP2 Warehouse | hub scale | yes | yes | no (box closed) |
| CP3 Delivery to customer | no scale at the door | yes | yes | only for open-box delivery |
| CP4 Return pickup | no scale at the door | return seal applied here | yes | yes (return check) |
| CP5 Return hub | hub scale | return seal | yes | yes (inspection) |

Hubs weigh every parcel on the sorting line, so an automatic scale gives one settled reading. A reading typed off a
display needs three. Only CP2 (a hub) can log a replaced courier seal or added packaging; the doorstep cannot,
because the delivery agent would be excusing a change in his own stage.

## 6. Scanning and the photo check

Every ID field has a **Scan** button (Chrome's built-in reader: QR, Code 128, Code 39, EAN-13, Data Matrix). The
box sticker is also the box's ID (`seal_qr`), so there is one field for it. After upload, the server reads the QR
codes in the photos itself and compares them with the IDs entered. If the photo shows a different seal from the one
typed in, the record is flagged ("conflict") and the flag is sealed into the evidence chain. This matters at CP3,
where the delivery agent records the checkpoint that closes his own stage.

Take TOP (the lid with the courier seal), FRONT (the box sticker) and SEAL (seal close-up). TOP and SEAL change at
the return pickup because the return seal goes on there, so CP5 compares those two faces with CP4, not CP1. FRONT is
always compared with CP1.

`docs/test_kit/TriNetra_Test_Kit.pdf` has QR labels and checkpoint-by-checkpoint entries for three dummy parcels
(legitimate, delivery-agent theft, customer swap); regenerate it with `python docs/test_kit/make_kit.py` (needs
`pip install qrcode`). `python docs/test_kit/run_kit.py` submits the same three parcels to a running capture server
(token `test123`) without the phone, with drawn photos carrying the real QR labels, and prints the verdicts;
`tests/test_test_kit_end_to_end.py` does the same inside the test suite.

## 7. Analyse

```powershell
python -m trinetra_link.cli app --captures-only   # console at http://127.0.0.1:8600, your captures only
```

New checkpoints appear on their own (the list refreshes every 5 s). Press Analyze.

## Limits

- Uploads need the server; there is no offline upload queue yet.
- Bluetooth scales cannot be read from the browser on most phones; hub weights are typed in.
- At the door, photos are the main evidence besides the seal IDs. A blurred or dark doorstep photo makes that
  checkpoint untrusted, and the system then abstains instead of guessing. Retake any photo the app flags.
