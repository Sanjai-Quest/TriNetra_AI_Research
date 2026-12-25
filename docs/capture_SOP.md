# TriNetra-Link: Checkpoint Physical Capture Standard Operating Procedure (SOP)

**Document Version:** 3.1.0  
**Target:** Physical Checkpoints CP1 to CP5  
**Applies to:** Field Operators, Staging Coordinators, and Ingest Clients  

---

## 1. Objective and Core Principles

This SOP defines the standardized, non-fabricable physical observation procedure across all five physical journey checkpoints (protocol v3.0):
- **CP1:** Origin hub, where the order is packed and sealed. Reference observation for every comparison. Recorded by origin hub staff.
- **CP2:** Warehouse (the carrier's sorting hub), after line-haul. Closes stage **S1** (forward transit). Recorded by warehouse staff.
- **CP3:** Delivery handover to the customer, recorded by the delivery agent before the customer takes the parcel. Closes stage **S2** (last mile, the delivery agent).
- **CP4:** Return pickup from the customer, recorded by the pickup agent when the return is collected. Closes stage **S3** (customer custody only).
- **CP5:** Return hub, after reverse transit. Closes stage **S4** (reverse transit). Recorded by return hub staff.

The shipped unit is the box itself. Its layers:
- **L1 courier seal** across the box opening. The forward seal (L1_FWD) goes on at CP1 and is recorded up to CP3; the customer cuts it to open the box. The pickup agent closes the box with a return seal (L1_RET) at CP4, recorded at CP4 and CP5.
- **L2 box sticker** on the side of the box. It is also the box ID (`seal_qr`) and stays on when the box is opened.
- **L3 item tag** on the item, and the item's **serial / IMEI**, inside the box.

What each checkpoint records (protocol v3.1, `CAPTURE_PLAN` in `trinetra_link/topology.py`):

| Checkpoint | Photos | Weight | Courier seal | Box sticker | Item tag, serial |
|---|---|---|---|---|---|
| CP1 Origin hub (packing) | yes | hub scale | L1_FWD applied | yes | yes |
| CP2 Warehouse | yes | hub scale | L1_FWD | yes | no, box closed |
| CP3 Delivery | yes | none, no scale at the door | L1_FWD | yes | only for open-box delivery |
| CP4 Return pickup | yes | none, no scale at the door | L1_RET applied | yes | yes, return check |
| CP5 Return hub | yes | hub scale | L1_RET | yes | yes, inspection |

A field the checkpoint does not record is scored as unknown there, never as missing or intact.

These definitions match the protocol (v3.0, which supersedes v2.5 and v2.6) and the pipeline: an anomaly first seen at CP(k+1) after an intact CP(k) is attributed to stage S(k).

**Key Mandates:**
1. Zero simulated or invented measurements. Every weight, photo, and serial number must reflect genuine empirical capture.
2. In the absence of automated BLE telemetry, records must be entered truthfully with `scale_status = MANUAL`.
3. Checkpoints must be recorded in strict chronological sequence ($CP1 \to CP2 \to CP3 \to CP4 \to CP5$).

---

## 2. Photographic Evidence Protocol

### 2.1 Fixed Angles & Framing
For every parcel at each checkpoint, capture photographic evidence under the following standardized angles:
- **Surface 1: Front Face (Orthogonal)**
  - Angle: Perpendicular $90^\circ \pm 5^\circ$.
  - Distance: $35 \text{ cm} \text{ to } 45 \text{ cm}$.
  - Framing: The full package front surface (including shipping label and barcodes) must be centered within the viewfinder guide.
- **Surface 2: Top / Seal Surface (Orthogonal or Isometric)**
  - Angle: $90^\circ$ overhead or $45^\circ$ isometric.
  - Distance: $30 \text{ cm} \text{ to } 40 \text{ cm}$.
  - Framing: Clearly captures the primary tape seam, tamper-evident tape, and carton closure flaps.
- **Surface 3: Tamper Seal Close-Up (Macro)**
  - Angle: Perpendicular $90^\circ$.
  - Distance: $10 \text{ cm} \text{ to } 15 \text{ cm}$.
  - Framing: Macro focus directly on the security seal QR code and serrated tamper micro-perforations.
- **Surface 4: Back Surface (Orthogonal)**
  - Angle: Perpendicular $90^\circ$.
  - Distance: $35 \text{ cm} \text{ to } 45 \text{ cm}$.

The courier seal faces (TOP and SEAL close-up) legitimately change at the return pickup, where the return seal goes
on. CP5 compares those two faces with CP4; every other face is compared with CP1. A logged seal replacement at the
warehouse moves the seal-face reference to CP2 in the same way.

### 2.2 Photo Count
- **Minimum Acceptable:** $\ge 2$ orthogonal surfaces (Front Face and Top/Seal Face).
- **Standard Protocol:** 4 images per checkpoint.

### 2.3 Lighting and Exposure Standards
- **Illumination:** Diffuse ambient lighting ($500 \text{ to } 1000 \text{ lux}$).
- **Glare Management:** Do not use direct, harsh on-camera flash directly perpendicular to glossy packaging tape. Angle flash or use ambient diffuse LED to maintain specular highlight fraction $< 15\%$.
- **Luminance Range:** Mean 8-bit grayscale luminance must satisfy $30 \le \bar{L} \le 240$.
- **Sharpness Floor:** Laplacian focus variance must satisfy normalized $\ge 0.10$ (sharp focus, zero hand-shake motion blur).
- **Resolution Floor:** Minimum $640 \times 480$ pixels; recommended $1280 \times 720$ pixels or higher.

---

## 3. Scale Protocol (hubs only: CP1, CP2, CP5)

Hubs weigh every parcel on the sorting line. An automatic scale (status `OK`) reports one settled reading; that is
enough. When the weight is typed off a scale display (status `MANUAL`), take three readings as below. CP3 and CP4
are not weighed: the app records them as `NOT_WEIGHED`.

### 3.1 Equipment Setup
- Position the digital balance on a solid, level, vibration-free surface away from direct HVAC air currents.
- Power on the scale and ensure zero tare indicator reads exactly `0.00 g`.

### 3.2 Repeated Measurement Procedure
1. Place the parcel on the center of the weighing platform. Wait 2 seconds until the display weight settles.
2. Record **Reading 1** ($w_1$).
3. Remove parcel from platform completely. Verify zero return.
4. Replace parcel on platform. Record **Reading 2** ($w_2$).
5. Remove and replace parcel once more. Record **Reading 3** ($w_3$).

### 3.3 Stability and Status
- **Spread Tolerance:** The absolute spread $\max(w_1, w_2, w_3) - \min(w_1, w_2, w_3)$ must not exceed $2.0 \text{ g}$.
- **Scale Status:**
  - If BLE automatic stream is active: `scale_status = OK`.
  - If manual entry from digital display: `scale_status = MANUAL`.
  - If balance display fluctuates continuously: `scale_status = UNSTABLE`.
  - If scale shows overload or error code: `scale_status = ERROR`.

---

## 4. Legitimate Packaging Modifications (Tare Adjustment)

Only a hub (CP2 in practice) may log a replaced courier seal or added packaging. A change logged at the doorstep is
ignored by the pipeline: the delivery agent would be excusing a change in his own stage.

In operational logistics, legitimate package reinforcement (e.g. carrier adding protective over-taping, corner reinforcements, or repacking into a protective pouch) may occur:
1. If legitimate packaging modification occurred, select **Permitted Packaging Change = YES**.
2. Measure and record the tare weight of the added packaging material in grams under **Tare Delta ($g$)** (`tare_delta_g`).
3. Note the operational carrier justification in the **Carrier Custody Log Notes**.

---

## 5. Security Seal and Unit Identity

1. **Security Seal QR:** Scan or transcribe the alphanumeric payload of the tamper-evident security seal. If the seal has been cut, re-taped, peeled, or substituted, record the new seal payload and add custody notes.
2. **Layered seals:** For each layer the checkpoint records (table in Section 1) enter the ID read and its state (INTACT, TORN, MISSING, UNREADABLE). The app hides the layers the checkpoint cannot see.
3. **Photo check:** the server reads the QR codes in the photos and compares them with the seal and sticker IDs entered. An entered ID that the photos contradict is flagged ("conflict") and sealed into the record.
4. **Identifier source:** Under *How were seal, serial and IMEI obtained?* choose **Scanned** or **Typed from the label** when they were read directly from the parcel, and **Read off the photos** only when they came from the photos. Set *Glare over a seal or defect?* to **Yes** whenever reflections hid part of a surface, even after re-capture.
5. **Serial Number:** Record the serial on the item itself, where the box is open (CP1, CP4, CP5).
6. **IMEI:** For cellular devices, verify IMEI matches expected documentation.

---

## 6. Error Handling & Remediation Checklist

| Error Condition | Immediate Operator Action |
|---|---|
| **Quality Gate Warning: Underexposed / Dark Image** | Relocate parcel under direct overhead diffuse light. Re-capture photo. |
| **Quality Gate Warning: Blurry / Out of Focus** | Tap screen to refocus on package printed text. Hold camera steady; re-snap. |
| **Quality Gate Warning: High Specular Glare** | Tilt camera $10^\circ$ to prevent directional reflection off packing tape. |
| **Scale Spread Exceeds 2.0g** | Check for draft, cord tension, or uneven feet. Re-tare scale and re-weigh. |
| **Network Failure during Ingest Upload** | The capture page does not buffer offline. Keep the page open, restore the connection and press Submit again; if the page was closed, re-capture the checkpoint and note it in the custody log. |
| **Server Rejection: Hash Mismatch** | Local file corrupted during transmission. Re-submit form. |
