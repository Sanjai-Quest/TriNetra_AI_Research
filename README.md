# TriNetra-Link: Deterministic Multimodal Chain-of-Custody Attribution

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Protocol](https://img.shields.io/badge/protocol-v2.6.0--amendment-success.svg)](research/amendments/AMENDMENT_v2.6.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**TriNetra-Link** is an algorithm, physical capture infrastructure, and benchmark dataset for attributing custodial discrepancy stages in multi-transfer supply chains. Using a metadata-only quality gate, multimodal physical reconciliation, and causal interval isolation, TriNetra-Link is designed to isolate the exact transition interval of physical package tampering or substitution while appropriately abstaining when evidence is degraded or indistinguishable.

---

## 1. Problem Formulation

In high-value retail logistics, packages traverse multiple custody transfer checkpoints before reaching the customer, and return packages traverse reverse transit before reaching the return processing hub:

```
[Origin Hub CP1] --S1--> [Warehouse CP2] --S2--> [Delivery CP3] --S3--> [Return Pickup CP4] --S4--> [Return Hub CP5]
                 line-haul               delivery agent           customer                 reverse transit
```

**Protocol v3.0 (Dec 2026)** uses five checkpoints so that every party that holds the parcel has its own stage; in particular the delivery agent (S2) and the customer (S3) are no longer merged. See `research/amendments/PROTOCOL_v3.0.md`. The topology is defined once in `trinetra_link/topology.py`.

**Protocol v3.1 (Dec 25 2026)** records at each checkpoint only what the person there can see: hubs weigh, the doorstep does not; CP2 and CP3 see only the outside of the closed box; the item tag and serial are read where the box is open (CP1 packing, CP4 return check, CP5 inspection). See `research/amendments/PROTOCOL_v3.1.md`.

When a package is compromised (staged item theft, doorstep substitution, carton tearing, or counterfeit resealing), conventional dispute systems fail:
1. **Endpoint Checks (CP1 vs. CP4):** Cannot localize which carrier or actor had custody when the tampering occurred.
2. **Terminal Checks (CP4-only):** Incur high false-accusation rates on terminal return facilities.
3. **Unlinked Sequential Testing ("Detection = Origin"):** Misattributes tamper to downstream stages whenever an earlier checkpoint had an underexposed camera, a missing photo, or an uncalibrated scale reading.

### The TriNetra-Link Approach

TriNetra-Link resolves these failure modes through three integrated pillars:
- **Metadata-Only Quality Gate:** Evaluates checkpoint trustworthiness $q_k \in [0, 1]$ from sensor metadata (lux proxy, blur, scale stability, temporal sequence) before feature extraction, ensuring quality assessment cannot leak discrepancy information.
- **Multimodal Physical Reconciliation:** Tests independent physical modalities against origin intake CP1:
  - *Tare-Adjusted Scale Weighing:* Characterized empirical noise std dev $\sigma$ and linearity drift $\delta$ per scale ($|w_b - w_a| > z\sqrt{\sigma_a^2 + \sigma_b^2} + \delta_a + \delta_b$).
  - *Identity Markers:* Security seal QR payloads, hardware serials, and IMEI continuity.
  - *Planar Homography Vision:* 4-corner perspective rectification and SSIM surface dissimilarity.
- **Causal Interval Isolation (Algorithm 1):** Binds the first anomalous trusted checkpoint $b = \min A$ and the last intact trusted checkpoint $a = \max \{k \in T : k < b, z_k = \text{INTACT}\}$. Attributes to stage $S_a$ if and only if $b = a + 1$ with no degraded intermediate checkpoints; otherwise produces selective two-class abstention:
  - `ATTR_ABSTAIN_DEGRADED`: A bounding or intermediate checkpoint was untrusted ($q_k < \theta$).
  - `ATTR_ABSTAIN_INDISTINGUISHABLE`: Multiple candidate stages are equally probable due to ambiguity or deliberate specular glare concealing defects.

---

## 2. Architecture & Algorithm

```mermaid
flowchart TD
    subgraph Inputs ["Multi-Checkpoint Telemetry (CP1 .. CP4)"]
        W["Weighing Readings (g)"]
        P["Multi-Surface Photos"]
        S["Seal QR & Serials"]
        M["Sensor EXIF & Timestamps"]
    end

    subgraph QualityGate ["1. Quality Gate (q_k in [0, 1])"]
        Q["q_k = q_scale * q_image * q_temporal"]
        T{"q_k >= theta?"}
    end

    subgraph Reconcile ["2. Multimodal Reconciliation vs CP1"]
        RW["Weight Anomaly Test (|w_k - w_1| > z*sigma + delta)"]
        RI["Identity Parity (Rules 1-6)"]
        RV["Homography Visual Dissimilarity (1 - SSIM)"]
        F["Modality Fusion: z_k in {INTACT, ANOM, UNK}"]
    end

    subgraph Attribution ["3. Causal Attribution (Algorithm 1 & Bayes)"]
        A1["Interval Isolation: b = min A, a = max Intact"]
        DEC{"b == a + 1 and no degraded in (a, b)?"}
        STG["ATTR_STAGE(a)"]
        DEG["ATTR_ABSTAIN_DEGRADED"]
        IND["ATTR_ABSTAIN_INDISTINGUISHABLE"]
        LEG["ATTR_CONFIRMED_LEGITIMATE"]
    end

    Inputs --> QualityGate
    QualityGate --> Reconcile
    Reconcile --> Attribution
    DEC -- Yes --> STG
    DEC -- Intermediate degraded --> DEG
    DEC -- Multi-stage gap --> IND
    T -- Intact through CP4 --> LEG
```

### Algorithm 1: Exact Attribution Pseudocode

```python
T = {k : q_k >= theta}
if 1 not in T:
    return ATTR_ABSTAIN_DEGRADED
A = {k in T : z_k == ANOM}
if not A:
    return ATTR_CONFIRMED_LEGITIMATE if K in T else ATTR_ABSTAIN_DEGRADED
b = min(A)
a = max({k in T : k < b and z_k == INTACT})
if any(q_k < theta for k in range(a + 1, b)):
    return ATTR_ABSTAIN_DEGRADED
if b == a + 1:
    return ATTR_STAGE(a)
return ATTR_ABSTAIN_INDISTINGUISHABLE
```

---

## 3. Physical Evaluation Protocol (Amendment v2.6.0)

Under Protocol Amendment v2.6.0, all human-reviewer calibration requirements (Gate E-3) were withdrawn. Ground truth is derived deterministically from an append-only filmed physical staging log via code committed and hashed prior to capture (Gate G-2).

### The 9 Scenario Cells of Protocol v3.0 ($N = 134$ Journeys per Unit)

| Cell | Physical Scenario | Ground-Truth Stage | Target Cohort $n$ |
|---|---|---|---|
| `intact` | Legitimate transit, unbroken physical custody | None | 30 |
| `permitted_flyer` | Legitimate logistics tare change (+15g flyer bag) | None | 12 |
| `forward_transit_damage` | Forward transit mechanical carton impact | $S_1$ | 14 |
| `warehouse_substitution` | Item and seals replaced with a decoy before the warehouse | $S_1$ | 14 |
| `last_mile_tamper` | Delivery agent opens the parcel and swaps or removes the item before handover | $S_2$ | 14 |
| `customer_tamper` | Return item replacement / counterfeit seal | $S_3$ | 14 |
| `reverse_transit_tamper` | Reverse transit carrier theft | $S_4$ | 12 |
| `degraded_evidence` | Tamper with bounding sensor error / blur / darkness | $\Omega^* = \text{DEG} \implies \text{ABSTAIN}$ | 12 |
| `ambiguous_evidence` | Tamper with defect hidden by deliberate specular glare | $\Omega^* = \text{IND} \implies \text{ABSTAIN}$ | 12 |

**Data Split (planned):** Proportional stratified partition into **27 calibration journeys** (threshold fitting) and **107 test journeys** (primary evaluation), to be recorded in `data/derived/split_manifest.json` once the journeys are staged.

**Operator logins.** With `TRINETRA_OPERATORS_FILE` pointing to an operator registry, the capture token is a personal login: its role decides which checkpoints the operator may record (hub staff CP1, CP2, CP5; delivery agent CP3; pickup agent CP4), the operator ID in the sealed record comes from the login, and photo locations are checked against the hub site or the delivery address (flagged, not rejected). Add an operator with `python -m trinetra_link.ingest.operators operators.json --id DA-0042 --role delivery_agent --role pickup_agent`.

---

## 4. Study Status — No Results Yet

**No physical journeys have been captured, so this repository reports no benchmark results.** Gate G-1 (preregistration) is complete; G-2 (truth commitment), G-3 (10-journey pilot) and G-4 (scale characterisation) are open and need the physical staging work described in `docs/capture_SOP.md`. See `STATUS.md` for the gate-by-gate state.

`python -m trinetra_link.cli demo run` executes the full pipeline on a **synthetic dry run (seed 777)** to show that every stage runs end to end. Its outputs are watermarked `SYNTHETIC DRY RUN — NOT A RESULT` and must not be cited as evidence about the method.

**Placeholder data.** `python -m trinetra_link.cli placeholder create` writes 120 simulated journeys (24 calibration / 96 test, protocol cell quotas) to `data/placeholder/` in the same layout as the real study, so fitting and E1–E3 can be run end to end before capture (`PLACEHOLDER=1 bash reproduce.sh`). Journey codes start with `PLACEHOLDER-`, every experiment refuses them without `--allow-synthetic-dry-run`, and every output is watermarked. When the physical journeys are captured to the real paths, `bash reproduce.sh` runs the same pipeline on them unchanged.

**Simulation study.** `python -m trinetra_link.sim.run_study main --out results/sim` generates a 960-journey simulated benchmark (scale faults, poor photographs, unreported glare and identifier misreads drawn independently of the scenario), fits on its calibration split and runs E1 (full and field masks) and the E3 ablations; `run_study sweep --param <name> --value <v>` runs the sensitivity points. These are simulated results that stress-test the method; they do not replace the physical study.

Experiments E1–E3 refuse to run on journeys that are not in the capture store. `--pipeline-self-test` lets them rebuild missing journeys from labels to exercise the code; those outputs are watermarked `PIPELINE SELF-TEST ON LABEL-BUILT JOURNEYS — NOT A RESULT`.

---

## 5. Quickstart & Reproduction

### Prerequisites
- Python 3.11+
- Virtual environment:
  ```bash
  python -m venv .venv
  source .venv/bin/activate  # On Windows: .venv\Scripts\activate
  pip install -e ".[dev]"          # add ,kit for the staging-kit PDF generator (reportlab)
  ```

### One-Command Reproduction
Runs the guards, the data linter and the test suite. If captured study data exist (store, split manifest, staging log, `scales.json`) it then fits on the calibration split and runs E1 (full and field masks), E2 and E3 with the fitted θ; otherwise it runs the watermarked synthetic dry run and says so.
```bash
bash reproduce.sh
PILOT_FILE=data/derived/pilot_journeys.json bash reproduce.sh   # also re-check Gate G-3
PLACEHOLDER=1 bash reproduce.sh   # whole study pipeline on 120 simulated placeholder journeys (NOT results)
```
Outputs are written to `results/reproduce_<timestamp>/`.

---

## 6. CLI Usage Guide

The unified research CLI is accessible via `python -m trinetra_link.cli`:

```bash
# 1. Scale Characterisation (Gate G-4)
python -m trinetra_link.cli scale record --scale-id SCALE_01 --load-g 500.0 -r 500.05 -r 500.02 -r 499.98
python -m trinetra_link.cli scale fit --scale-id SCALE_01

# 2. Pilot Verification (Gate G-3) — needs the 10 captured pilot journeys
python -m trinetra_link.cli pilot check --fixtures data/derived/pilot_journeys.json

# 3. Staging Cohort Assignment & Stratified Split
python -m trinetra_link.cli staging assign --n 120 --seed 42
python -m trinetra_link.cli split --seed 42

# 4. Truth Commitment (Gate G-2) & Derivation
python -m trinetra_link.cli truth commit --salt "secret-salt"
python -m trinetra_link.cli truth derive
python -m trinetra_link.cli truth audit --sample 0.25

# 5. Fit Thresholds (Calibration Split Only)
python -m trinetra_link.cli fit --split calibration --db data/trinetra_store.sqlite

# 6. Run Empirical Experiments with the fitted theta
python -m trinetra_link.cli eval e1 --split test --db data/trinetra_store.sqlite --theta <fitted> --mask full
python -m trinetra_link.cli eval e1 --split test --db data/trinetra_store.sqlite --theta <fitted> --mask field
python -m trinetra_link.cli eval e2 --split test --db data/trinetra_store.sqlite --theta <fitted>
python -m trinetra_link.cli eval ablations --split test --db data/trinetra_store.sqlite --theta <fitted>

# Synthetic end-to-end dry run (watermarked, not a result)
python -m trinetra_link.cli demo run

# 7. Launch Ingest API and Mobile Web Capture (token required; CORS off unless TRINETRA_CORS_ORIGINS is set)
export DEVICE_INGEST_TOKEN=<long random token>
python -m trinetra_link.cli serve --port 8000

# 8. Launch Blinded Research Viewer Web App
python -m trinetra_link.cli viewer --port 8501
```

---

## 7. Using TriNetra-Link: Console, Capture Page and Evidence

### TriNetra-Link Console (analyse a journey)
```bash
python -m trinetra_link.cli app            # http://127.0.0.1:8600  (add --host 0.0.0.0 to open it from a phone)
```
The console lists the five demo journeys in `TriNetra_Demo_Inputs/` and every journey you capture into `Real_Inputs/`.
- **Inputs first:** pick a journey to see its photos, weights and seals at CP1 to CP5.
- **Analyze journey:** runs the pipeline with the fitted settings (see `THETA, GAMMA` in `trinetra_link/console/app.py`; weight test z = 3).
- **Result:** the route strip marks the responsible stage, or the stages the evidence cannot settle. The verdict comes with its reason and the operational decision, a weight chart shows the scales' noise band, and each checkpoint opens a face-by-face comparison with its reference (CP1, or CP4 for the seal faces after the return seal goes on).
- **Download report (PDF):** a one-page dispute report with the verdict, the checkpoint table, the CP1 photo comparison, the evidence status and fingerprints.

### Capture page (record a checkpoint from a phone)
```bash
export DEVICE_INGEST_TOKEN=<long random token>      # PowerShell: $env:DEVICE_INGEST_TOKEN = "..."
python -m trinetra_link.cli serve --port 8000       # open http://<PC-IP>:8000 on the phone
```
- **Live checks:** every photo is checked the moment it is taken, with the quality gate's own rules (dark, blurry, glare, resolution), and the page says how to fix it. Taking the same side again replaces the photo. Hub weighings are checked as they are entered; the doorstep checkpoints are not weighed.
- **Time and place:** each photo records the phone's time (with timezone) and GPS location with accuracy, and the server records its own receive time.
- **Saved folder:** each submitted checkpoint is written to `Real_Inputs/<journey>/`: `journey.json`, `readings.csv`, original photos in `images/`, and stamped copies in `images_stamped/` showing journey, checkpoint, time and place under the photo. The originals are never altered, because the photo comparison would read a printed stamp as a change.

### Evidence you can trust
- **Evidence chain:** every checkpoint is sealed with a SHA-256 fingerprint of its readings, seals, IDs, notes, photo hashes, photo times and places, linked to the previous checkpoint. Editing a value, replacing a photo, or removing or reordering a checkpoint is reported, naming the checkpoint.
- **Time-and-place checks:** a photo taken more than 15 minutes before its checkpoint was uploaded, or photos of one checkpoint taken more than 200 m apart, are flagged for a person to review. They never change the verdict.
- **Privacy:** location is personal data (CP3 is usually a customer's home). The phone asks for permission, and `Real_Inputs/` is git-ignored so captures are not pushed by accident.

### Demo inputs (one journey per output type)
`TriNetra_Demo_Inputs/` holds five simulated journeys: legitimate, return courier at fault, degraded middle checkpoint, no CP1 reference, and glare. Run all of them with:
```bash
python TriNetra_Demo_Inputs/run_demo_input.py TriNetra_Demo_Inputs --all    # 5/5 demo inputs gave the expected output
```
`run_demo_input.py Real_Inputs/<journey>` runs a captured journey the same way. `calibrate_scale.py` sets a scale's noise from ten repeated readings.

---

## 8. Blinded Research Viewer

TriNetra-Link includes a read-only visualizer for demonstration and figure generation (`http://127.0.0.1:8501`):
- Timeline view of checkpoints CP1 through CP4.
- Aligned multi-surface photographic evidence.
- Interactive Weight Trace with $\pm 3\sigma$ calibrated scale uncertainty bands.
- Quality factors $q_k$ and alerts.
- TriNetra-Link attribution verdict, posterior distribution, and causal rationale.
- **Strict Double-Blind Guarantee:** Staging logs, ground truth labels, and reviewer keys are stripped before response rendering.

---

## 9. Repository Layout

```
.
├── config/                     # Quality gate parameters (quality.yaml)
├── data/
│   ├── derived/                # Scales config, split manifest, quality floors
│   ├── public/                 # Public benchmark datasets
│   └── restricted/             # EMBARGOED: Staging logs and truth assignments (git-ignored)
├── docs/                       # SOPs, Datasheet, JSON schemas, architectural decisions
├── legacy/                     # Archived Phase 1 & 2 prototypes, tests and superseded V3 docs
├── research/
│   ├── amendments/             # Formal protocol amendments (AMENDMENT_v2.6.md)
│   └── reviewed_v2/            # Preregistration protocol v2.5
├── results/                    # Run outputs (git-ignored; empty until the study runs)
├── tests/                      # 141 automated unit & integration tests
├── TriNetra_Demo_Inputs/       # Five simulated journeys (one per output type), runner, generator, scale calibration
├── Real_Inputs/                # Journeys captured with the capture page (created on first upload; git-ignored)
├── trinetra_link/              # Core TriNetra-Link Python package
│   ├── attribution/            # Algorithm 1, Bayesian coalescence, operational policy
│   ├── baselines/              # Baselines B1 through B5 implementations
│   ├── eval/                   # E1, E2, E3 experiments and metric calculators
│   ├── console/                # TriNetra-Link Console web app and the PDF dispute report
│   ├── ingest/                 # FastAPI ingestion API, mobile capture page with live checks, folder export
│   ├── integrity/              # Evidence chain (SHA-256 fingerprints), photo stamps, time-and-place checks
│   ├── quality/                # Metadata-only quality gate (q_k in [0, 1])
│   ├── reconcile/              # Weight, identity, and visual homography reconcilers
│   ├── scale/                  # Empirical scale characterisation and noise fitting
│   ├── sim/                    # Simulation study: generator, fitting/evaluation driver, runner
│   ├── schema/                 # Pydantic models and JSON schema exports
│   ├── staging/                # Cell assignment, staging log, and determinability rule
│   └── viewer/                 # Blinded research visualizer web application
├── CITATION.cff                # Citation File Format metadata
├── pyproject.toml              # Package metadata and dependencies (pip install -e ".[dev]")
├── LICENSE                     # MIT License (code) + CC BY 4.0 (data/docs)
├── reproduce.sh                # Automated reproduction script
└── STATUS.md                   # Real physical trial execution tracking
```

---

## 10. Citation & License

If you use TriNetra-Link in your research, please cite:

```bibtex
@article{trinetralink2026,
  title={TriNetra-Link: Deterministic Multimodal Chain-of-Custody Attribution Under Physical Degradation},
  author={TriNetra Research Initiative},
  journal={arXiv preprint},
  year={2026},
  url={https://github.com/Sanjai-Quest/TriNetra_AI_Research}
}
```

- **Software:** Licensed under the [MIT License](LICENSE).
- **Dataset & Documentation:** Licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE).
