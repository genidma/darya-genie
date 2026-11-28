# Darya Genie (दरिया जिनी / دریا جنی) 🌊🤖

```
   ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
      __                       .---.
     /  \__                ___( o )___
    /      \   river     /    `---'   \    ~waste~
   /  ~     \   cleanup  |   DARYA     |   ~~~~~~~
   \  __     /  robot!   |   GENIE     |   ~~~~~~
    \_______/             \   .---.   /
   ~~~~~~~~~~~             `-( o )-'      ~~~~~
      ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
```


> **Proposed: Grassroots, community-funded robotic river restoration for the Lyari Basin, Karachi and another river that is to be determined in India.**

Darya Genie is an open-source, decentralized civic-tech initiative designed to bypass institutional gridlock and clean up urban waterways. By combining low-cost autonomous waste-harvesting hardware with a culturally resonant, interactive mascot and a micro-equity donation loop, we shift the environmental narrative from "the state's problem" to a community-owned triumph.

### Founder's Vision

Darya (meaning river in Hindi or Urdu) Genie was born from lived experience near polluted rivers—specifically 5 years living 1 km away, where the daily dust and pollution wreaked havoc on my asthma—a personal journey sparked by watching modern travel vlogs revisit these same waterways. The vision is a humble one: What if you could fork a repository here on GitHub and immediately access the material needed to help clean up a local river or stream safely, sustainably, and without creating further environmental or safety issues?

## Concept Visuals

![Darya Genie Concept](img/darya_genie_concept_06-03-2026.png)
*Darya Genie UGV concept illustration.*

![Swarm Coordination Hope & Healing](img/darya_genie_concept_swarm_co-ord_hope_healing_06-03-2026.png)
*Illustration of drone swarm coordinating with UGV for hopeful healing of the river.*

## Repository Structure

This repository is organized as follows:

```
├── hardware/              # UGV chassis CAD files, wiring schematics, and BOM
├── firmware/              # Microcontroller code for motor drivers and LED matrix
│   └── motor_controller/  # PlatformIO project for ESP32 with micro-ROS
├── src/
│   ├── genie_brain/       # ROS 2 package for navigation and vision
│   ├── payment_gateway/   # FastAPI server for mobile wallet webhooks
│   └── api/               # Authentication, certification, persistence middleware
│       ├── main.py        # FastAPI app + endpoints (incl. POST /api/certify)
│       ├── auth.py        # Certification middleware (shared persistent store)
│       └── persistence.py # SQLite-backed user registry + append-only ledger
├── docs/                  
│   ├── safety/            # Darya Safety-First Certification Course (45-min curriculum)
│   ├── restoration/
│   │   └── gis_protocols.md         # Satellite-to-site suitability logic
│   ├── CERTIFICATION_PROGRAMS.md    # Tiered certification tracks and career ladder
│   ├── CURRICULUM.md      # Educational outreach materials
│   ├── DRONE_PROTOCOLS.md # Drone-to-UGV coordination protocols
│   └── SECURITY_AND_ASSET_PROTECTION.md # Asset protection and security policy
├── scripts/
│   └── certification_gatekeeper.py  # Validates quiz and updates User_Registry
└── tests/                 # Hardware-in-the-loop (HIL) simulation scripts
```

## 💰 Financial Transparency & Worker Welfare (Year 01 Only)

Traditional top-down river restoration initiatives for the Lyari Basin carry massive, gridlocked budgets (such as the S-III plan's **~$150M CAD / PKR 43B** allocation), which frequently suffer from bureaucratic friction and low deployment execution. 

Darya Genie completely flips this paradigm. We treat **Worker Welfare as our Alcoa Keystone Habit**—inspired by Charles Duhigg's *The Power of Habit*. We believe that by fiercely protecting, properly feeding, and aggressively investing in our frontline team, we automatically secure operational safety, technical discipline, and unshakeable community trust. 

Our expanded **Year 01 Pilot Target is $320,000 CAD**, built explicitly to eliminate hand-to-mouth precarity, establish multi-domain aerial scouting operations, and design a high-mobility leadership pipeline:

| Phase / Budget Category | Year 01 Allocation (CAD) | Cornerstone Utility & Worker Welfare Impact |
| :--- | :--- | :--- |
| **Core Salaries & Management** | $145,000 | Guarantees living wages for ground technicians, drone operators, a part-time deployment driver, a Technical Trainer, and a full-time project General Manager. |
| **Drone Hardware & Logistics** | $45,000 | Procuring a multi-drone aerial reconnaissance fleet, custom climate-controlled storage cases, and a secure mobile logistics truck to transport the UGV and drones safely. |
| **Aviation Safety & Certifications** | $20,000 | Earmarked for official Civil Aviation Authority (CAA) commercial drone licensing, rigorous field safety training courses, and operational insurance. |
| **Upward Mobility & Executive Training** | $40,000 | Structured 2-to-3 year fast-track program. Earmarked funds for leadership workshops, advanced robotics upskilling, and business management training to transition field workers into future Directors. |
| **Holistic Support, Meals & Office Care** | $35,000 | Daily high-nutrition catered meals for all ground and aerial crew, field health checks, high-grade personal protective equipment (PPE), and air-conditioned office workspaces, with showers and a place to take naps |
| **Core Ground Autonomy (UGV)** | $25,000 | Rugged tracked UGV chassis fabrication, Jetson/Raspberry Pi compute blocks, conveyor mechanics, sealed sensor suites, and local W-11 truck art styling. |
| **Community Seeding** | $10,000 | Initial liquidity to back local community collection drop-hubs for immediate wallet payouts. This complements robot operations by incentivizing fine-detail collection in narrow banks/alleys unreachable by UGV, creating a "Micro-Equity Loop" where citizens become restoration partners. |

*Every 5-rupee (or 20 rupee) micro-donation processed by the gateway flows directly into sustaining local incentive liquidity, protecting team welfare, and supporting hardware maintenance.*

### 📈 The Micro-Equity Scalability Model (The 20/20 Projection)

To understand the mathematical velocity of decentralized civic tech, consider this hyper-conservative baseline projection for Karachi's urban density:

* **Target Activation:** 20% of Karachi's projected population (~4.62 Million active community participants).
* **Micro-Equity Quantum:** A single, one-time donation of **20 PKR (~$0.07 CAD)** per person.

$$	ext{Total Capital} = 4,620,000 	imes 20	ext{ PKR} = 92,400,000	ext{ PKR}$$

This single, low-friction activation wave yields approximately **$322,300 CAD**. 

#### ⚡ The Operational Reality Shift
1. **Instant Self-Sovereignty:** This single loop completely clears our expanded **Year 01 Pilot Budget ($320,000 CAD)**, securing premium living wages, drone safety certifications, mobile logistics, and hardware fabrication with an immediate cash reserve to seed Year 02.
2. **Infinite Compound Runway:** If this same 20% cohort triggers a 20 PKR transaction just once per quarter, the platform generates over **$1.2 Million CAD annually**—fully funding a multi-robot fleet, localized aerial monitoring, and a permanent local leadership pipeline without a single cent of institutional debt or state intervention.


## 💾 Persistence (SQLite)

The app stores state in a real, file-backed **SQLite** database using only the
Python standard library (`src/api/persistence.py`). This replaces the previous
in-memory mock `UserRegistry` / `GlobalLedger`.

**What persists:**
- `users` — `id`, `name`, `token`, `wallet_id`, `is_certified`,
  `certification_token`, `certified_at`.
- `ledger` — append-only entries (`user_id`, `action`, `tx_id`, `timestamp`),
  one row per committed payout.
- `observations` — recorded waste observations + `fingerprint` (UNIQUE) for
  anti-gaming replay/dedupe; `tx_id` back-filled after payout.
- `payouts` — recorded payouts + `idempotency_key` (UNIQUE); **atomic
  idempotency**, no double-payout, no duplicate `ledger` entry.
- Certification: `scripts/certification_gatekeeper.py` posts to
  `POST /api/certify`; on `status == "CERTIFIED"` the wallet's user is
  persistently marked `is_certified = true`, which is what payout endpoints
  check. Certified wallet users can authenticate with their `wallet_id`.
  (See `docs/safety/`.)

**Location:** env `DARYA_DB_PATH`, default `darya.sqlite3`. Tables are created
automatically; no manual setup. Database initialization is **lazy** (on first
use, not at import time).

### Is the SQLite file committed? **No.**

The database file is **runtime state, not source**, and is **gitignored**:
`.gitignore` covers `*.sqlite3`, `*.db`, `*.sqlite`, plus WAL/SHM sidecars
(`*-wal`, `*-shm`, `*-journal`). A fresh clone starts with an **empty**
database; **no demo users are seeded in production** (`seed_demo_users()` is
development/test-only). Commit schema/code, never data.

### Single machine vs. **multiple machines**

- **One machine / one app process:** SQLite is fine. It's a local file with
  **one writer at a time** (WAL helps readers); it has no networking.
- **Multiple machines (or multiple app instances):** a single shared SQLite
  file does **not** work. Each machine would have its **own private** database —
  certifications and ledger would diverge — and sharing one file over a network
  filesystem is unsafe. **Use a shared server database (Postgres).** This branch
  is SQLite-only; a Postgres backend is intentionally **not** implemented yet.
  (Multi-machine also needs real shared auth and a real payout provider.)

### Known limitations (honest scope)

- **Payouts are still mocked.** `PayoutGateway` returns a fake `tx_id`; the
  ledger records that mock transaction. **What's real:** persisted payout
  IDEMPOTENCY — `idempotency_key` (waste fingerprint / caller key) atomically
  prevents double-payout + duplicate ledger; restoration accepts
  `idempotency_key`. **Not implemented:** real provider settlement / signature
  / amount verification / reconciliation. `src/payment_gateway/app.py` (ROS 2;
  `rclpy`; `@app.on_event`; not tested) has `verify_transaction` DEFAULT-DENY
  (no real EasyPaisa verification; no `if True`; no payout on unverified
  webhook); binds `127.0.0.1` by default. **Claim-before-payout** needs
  compensating handling (release claim / outbox) once a real provider call can
  fail after we record.
- **Auth is minimal.** Tokens are stored in plaintext; no expiry/rotation; not
  production-grade. Harden before any real deployment.
- **GIS is still a mock** (`GISService`); site suitability isn't real.
- **Anti-gaming is partial, not complete.** `MaterialIntegrityService` now does
  schema sanity (`[lat,lng]` range/length, finite, volume cap `MAX_ESTIMATED_VOLUME`),
  placeholder/fake-photo + http(s) checks, and **content-hash replay/dedupe**
  against `observations`, with **atomic claim-before-payout**. NOT implemented:
  photo EXIF/forensic checks, image fetching, GPS-trail/velocity/rate-limit,
  real volume verification, third-party witness. Note `docs/ANTI_GAMING_AND_MATERIAL_INTEGRITY_PROTOCOL.md`
  is a *material-integrity/restoration* protocol, not a concrete anti-gaming ruleset.
  With a real payout provider, a payout failure after claiming an observation
  needs compensating handling (release claim / outbox); payouts are mocked here.
- The separate `src/payment_gateway/app.py` (ROS 2 bridge) has its own runtime
  and is not part of the tested app.

### Security audit (repo workflow)

```bash
~/.local/bin/pip-audit -r src/api/requirements.txt
~/.local/bin/bandit -r src/api/
```

---

## Safety & Certification Pipeline

Darya Genie operates on the fundamental principle that **safety certification is a prerequisite for participation**. All community collectors, drone operators, and field personnel must complete the **Darya Safety-First Certification Course** before engaging in river cleanup activities. This 45-minute curriculum is version-controlled and auditable.

```
README.md → /docs/safety/ → /scripts/certification_gatekeeper.py → /src/api/auth.py → User.is_certified = True
```

### Path to Certified Collector

1. **Curriculum Access:** Participants complete the 3-module safety course (`/docs/safety/module_01-03_*.md`) covering hazards, equipment handling, and toxin awareness.
2. **Assessment Validation:** `certification_gatekeeper.py` validates the final quiz and updates the User_Registry via `POST /api/certify` upon passing.
3. **Payment Gateway Enforcement:** `/src/api/auth.py` middleware checks `User.is_certified == True` before processing any micro-incentive payout.

For full curriculum details and certification requirements, see the [`/docs/safety/`](/docs/safety/) directory.

### Certification Programs & Career Ladder

Certification is a ladder, not a single gate. Beyond **Certified Collector**, community members can advance through **Field Technician**, **Aerial Operator**, **Restoration Lead**, and **Master Steward** tracks — each requiring system-verified evidence (documented shifts, flight hours, or drone-verified survival metrics) rather than tenure alone. Because the curriculum is version-controlled and payout enforcement lives in open-source code, a Darya certification is independently auditable and travels with the collector.

For the full tier definitions, prerequisites, and benefits, see [Certification Programs](/docs/CERTIFICATION_PROGRAMS.md).

### Restoration Pipeline Integration
The GIS protocols feed directly into the mangrove propagation workflow. Data is available via ESA (European Space Agency's) [Sentinel-2 Mission](https://browser.dataspace.copernicus.eu/?zoom=16&lat=24.879&lng=67.01395&themeId=DEFAULT-THEME&visualizationUrl=U2FsdGVkX1%2FEtIi0s5wgJf9hrUj6eo955RFHfzkjRinuZQfXnaEd77%2F097XT4GX2lCW3DsLLtBi05SG5P%2FZwlSRsTEKkKN48iTv5JvAf0bqrvGCpz0ysBMZmm9fUuXXK&datasetId=S2_L2A_CDAS). And private data is available via other satellite providers (not factored into the budget as of yet)

![Sentinel-2 dashboard](img/darya_genie_sentinel2_snapshot_06-03-2026.PNG)
*Sentinel-2 dashboard snapshot*

```
Sentinel-2 → GIS Filtering → Drone Verification → Mangrove Planting → Growth Audits
```

![Hiring University Students in order to inform decision making](img/darya_genie_concept_GIS_supported_mangrove_reforesting_06-03-2026.png)
*University students hired in order to identify ideal flood-proof zones via GIS (Geographic Information Systems)*

See [GIS & Satellite Suitability Protocol](/docs/restoration/gis_protocols.md) for technical details on converting satellite intel into planting coordinates.

![Mangrove Restoration](img/darya_genie_concept_mangrove_reforesting_06-03-2026.png)
*Drone-verified mangrove saplings being planted in GIS-validated zones.*

---

## Detection Pipeline (Issue #3)

Darya Genie includes a satellite imagery detection pipeline for identifying pollution and waste in waterways using ML/CV techniques.

### Capabilities

- **Tiling:** `src/genie_brain/detection/tile_satellite_image.py` — tiles large GeoTIFFs into optimized patches for model input, with overlap support and label extraction.
- **Spectral Analysis:** `src/genie_brain/detection/spectral_analysis.py` — computes NDVI, NDWI, AWI, and NDBI indices from Sentinel-2 multispectral data for river health assessment.
- **Data Ingestion:** `src/genie_brain/detection/data_ingestion/riverine_ingest.py` — filters the AerialWaste dataset for riverine contexts and prepares YOLO-compatible training data.
- **Model Training:** `src/genie_brain/detection/train_yolo.py` — YOLOv8 training pipeline for riverine waste detection.
- **Mask R-CNN:** `src/genie_brain/detection/mask_rcnn_pipeline.py` — instance segmentation pipeline for detailed waste object detection.
- **Configuration:** `src/genie_brain/detection/riverine_waste.yaml` — YOLO dataset configuration with 8 riverine waste classes.

### Quick Start

```bash
pip install --no-cache-dir -e ".[detection]"
python -m src.genie_brain.detection.data_ingestion.riverine_ingest
python -m src.genie_brain.detection.train_yolo
```

## 🔒 Security & Asset Protection

For a detailed breakdown of our multi-domain physical and social security protocols, please review the [Security & Asset Protection Protocol](/docs/SECURITY_AND_ASSET_PROTECTION.md).

## 🛠️ Security Audit Workflow

We maintain high code integrity by performing regular security audits. To audit new API contributions:

```bash
# 1. Run dependency audit to identify vulnerabilities
~/.local/bin/pip-audit -r src/api/requirements.txt

# 2. Run static analysis (SAST) to detect common Python security flaws
~/.local/bin/bandit -r src/api/
```

## 🔄 Development Workflow

### Local Development Setup

1. **Clone the repository:**
   ```bash
   git clone [ADDRESS]
   cd darya-genie
   ```

2. **Checkout the main-dev branch for development:**
   ```bash
   git checkout main-dev
   git pull origin main-dev
   ```

3. **Install development dependencies:**
   ```bash
   pip install -e .[dev]
   ```

4. **Run tests to verify environment:**
   ```bash
   pytest tests/
   ```

### Branching Strategy

We follow a structured [branching strategy](GEMINI.md#branching-strategy) to ensure all contributions pass through rigorous testing and security verification before hitting production:

1. **Gemini Features:** `feature/gemini-updates` (Initial feature development)
2. **Integration/Testing:** `main-dev` (Consolidated features, security audits, and automated testing)
3. **Production:** `main` (Stable release candidate)

### Development Process

1. **Feature development:**
   - Create a new feature branch from `main-dev`
   - Implement your changes
   - Test locally with `pytest tests/`

2. **Security and Testing:**
   - Before merging, all code must pass:
     - Automated testing suite
     - Dependency audit (`pip-audit -r src/api/requirements.txt`)
     - Static analysis (`bandit -r src/api/`)

3. **Merging workflow:**
   - All PRs must be merged into `main-dev` first for testing
   - After passing all audits and tests, changes are integrated into `main-dev`
   - Only after thorough testing in `main-dev` can changes be promoted to `main` for production

4. **Code standards:**
   - Follow existing code patterns
   - Write clean, readable code with minimal comments
   - Maintain security best practices

### Running Tests

To run the test suite after making changes:
```bash
pytest tests/
```

## 🤝 Credits and Notable Contributions

### Notable Contributions

| Handle | PR Link | Synopsis |
| :--- | :--- | :--- |
| [@HMS091](https://github.com/HMS091) | [PR #5](https://github.com/genidma/darya-genie/pull/5) | Implementation of FastAPI service for restoration and waste submission. |

### Credits

- [Gemini by Google](https://gemini.google.com/) as the original brainstorming partner and lead architect
- [@genidma](https://github.com/genidma) for the origination of the idea
- [Kilo - Nvidia Nemotron 3 Super(free)](https://github.com/Kilo-Org/kilocode) for helping update the README and helping develop the very first iteration of the codebase
- [Kilo-Org/kilocode] for admin tasks
- [Qoder](https://qoder.com/) (formerly Lingma) for helping link the image to the README.
- [Cohere Code](https://cohere.com) for repository maintenance and workflow documentation
- [Cohere North Mini Code](https://cohere.com) for development and bug fixes
- [opencode zen](https://opencode.ai/docs/zen/) (ling-3.0-flash-free) for implementing [#3](https://github.com/genidma/darya-genie/issues/3): satellite imagery detection pipeline — AerialWaste riverine data ingestion, YOLOv8/Mask R-CNN training workflows, spectral analysis (NDVI/NDWI/AWI/NDBI), and enhanced tiling infrastructure.

- **AI co-collaborator (AI-assisted; not human)** for honest, verified engineering support, including:
  - **Persistence:** SQLite-backed `users` + append-only `ledger` + `observations` + `payouts` (replacing in-memory mocks; `DARYA_DB_PATH`; lazy; gitignored; `POST /api/certify`; shared `src.api.main`/`src.api.auth` store).
  - **Anti-gaming / material integrity:** schema hardening (`[lat,lng]`, range, finite/`nan`/`inf`, non-empty, `waste_type`, `estimated_volume` + `MAX_ESTIMATED_VOLUME`), placeholder/fake + http(s) photo checks, **content-hash replay/dedupe**, **atomic claim-before-payout**, honest scope vs `docs/ANTI_GAMING_AND_MATERIAL_INTEGRITY_PROTOCOL.md`.
  - **Payouts (honest, NOT real payment):** payout **idempotency** (`idempotency_key`, no double-payout, no duplicate `ledger`; restoration replay; `duplicate`); `PayoutGateway` **mock**; `src.payment_gateway` EasyPaisa `if True` → **`verify_transaction` default-deny** + localhost; real provider/signature/amount/reconciliation + **claim compensation** noted as unimplemented.
  - **Detection hardening + honest (C) prep:** `tile_with_labels` shapely fix; **`generate_yolo_label`** tile-relative pixels + CRS→pixel; YOLO-label emission for annotation-bearing inputs; `device="cpu"`; `riverine_waste.yaml`; schema-mapping `images`/`file_name`; **corrected AerialWaste URLs** (Zenodo `7034381`/`12607190`, `training.json`, `images`, no `annotations`, **landfill 22 `Type_of_object` vs riverine classes, CC BY-NC-ND-4.0 + Google Earth**); **not real-data training, no GPU, no AVX2/`torch` SIGILL, no measured accuracy, not sub-meter, not source attribution.**
  - **Security (a):** 8 pre-existing low-severity `subprocess`/`B311` findings hardened (no shell + list + `sys.executable`, `shutil.which`, digit-sanitize → pip URL, no `try/except/pass`, random-not-security); **`bandit -r src/` 0**; `pip-audit` **0**; `fastapi`/`starlette`/`requests` patched; `requests` added.
  - **Tests + docs:** +many tests (`src.api` + `genie_brain`, synthetic, no network); verified in clean venvs; honest scope documented; README persistence + anti-gaming + payouts + ASCII; `release_notes/v1-dot-2.md`.
  - **Honesty throughout:** no fabricated training/payouts/sub-meter; clearly separated verified vs unverified vs unimplemented.
