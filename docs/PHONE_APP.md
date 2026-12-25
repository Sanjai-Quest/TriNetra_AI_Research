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
sees only their checkpoints (a delivery agent sees CP3 Delivery and CP4 Return pickup). Photos taken away from the
hub site or the delivery address are flagged in the record. To set a delivery address, create the journey with
metadata `{"delivery_lat": ..., "delivery_lon": ...}`.

| Role | Checkpoints |
|---|---|
| origin_hub_staff | CP1 Origin hub |
| warehouse_staff | CP2 Warehouse |
| delivery_agent | CP3 Delivery to customer |
| pickup_agent | CP4 Return pickup |
| return_hub_staff | CP5 Return hub |

## 5. Scanning

Every ID field (journey code, box seal QR, serial, IMEI and the four layered seals) has a **Scan** button. It uses the
barcode reader built into Chrome on Android (QR, Code 128, Code 39, EAN-13, Data Matrix). A scanned value sets "How
were seal, serial and IMEI obtained?" to *Scanned*, and scanning the box seal QR also fills the box sticker field.
`docs/test_kit/TriNetra_Test_Kit.pdf` has QR labels and checkpoint-by-checkpoint entries for three dummy parcels
(legitimate, delivery-agent swap, customer swap); regenerate it with `python docs/test_kit/make_kit.py` (needs
`pip install qrcode`).

## 6. Analyse

```powershell
python -m trinetra_link.cli app               # console at http://127.0.0.1:8600
```

The journey appears under "Your captures". Press Analyze.

## Limits

- Uploads need the server; there is no offline upload queue yet.
- Bluetooth scales cannot be read from the browser on most phones; weights are typed in. The old Android
  prototype in `android/` has Bluetooth scale code but is not connected to TriNetra-Link.
