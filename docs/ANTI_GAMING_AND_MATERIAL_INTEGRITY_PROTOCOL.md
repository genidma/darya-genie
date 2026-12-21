# Anti-Gaming & Material Integrity Protocol

**Document Version:** 1.1  
**Effective Date:** 2026-12-21  
**Status:** Draft (weights provisional; tune with field data)  
**Classification:** Operational Policy

---

## Purpose
This protocol defines how Darya Genie protects stewardship incentives and restoration records from low-effort gaming, duplicate claims, and unverifiable material observations. It complements the restoration workflow by making integrity checks explicit, auditable, and tunable.

---

## 1. Current Enforcement (implemented)

The API currently applies **hard-gate** checks before accepting a material observation payout (`src/api/main.py`, `MaterialIntegrityService`).

| Check | Current rule | Result |
|---|---|---|
| Photo evidence | `photo_url` must start with `http://` or `https://` and must not contain placeholder markers (`fake`, `placeholder`, `nophoto`, `no-photo`, `none`) | Reject |
| Waste type | `waste_type` must not be empty | Reject |
| Volume sanity | `estimated_volume` must be finite, `> 0`, and `<= 1,000,000` | Reject |
| GPS sanity | Coordinates must be `[lat, lng]`, finite, lat in `[-90, 90]`, lng in `[-180, 180]` | Reject |
| Replay / duplicate | Observation fingerprint must not already exist in persistent store | Reject |
| Payout idempotency | Payouts use an idempotency key; duplicate payout requests return the existing payout | Return existing payout (no double-payout) |

**Note:** These checks are necessary but not sufficient. They do not prove the photo is real, recent, or from the claimed location.

---

## 2. Provisional Integrity Scoring Weights (for review/tuning)

The weights below are a **proposed** scoring model for future risk scoring. They are **not yet enforced as a weighted score** in the API. They should be revised with field data, false-positive review, and community input.

| Signal | Proposed weight | Rationale | Current status |
|---|---:|---|---|
| Photo authenticity / forensic check | 0.25 | Detects reused, synthetic, or placeholder evidence | Not implemented |
| GPS/location validity & trail consistency | 0.20 | Confirms observation is in a plausible location | Partial (range checks only) |
| Replay/duplicate fingerprint match | 0.20 | Prevents same observation being paid twice | Implemented as hard gate |
| Volume/rate sanity | 0.15 | Limits absurd or inflated self-reported volumes | Implemented as cap/hard gate |
| Time/velocity plausibility | 0.10 | Flags impossible travel or rapid-fire submissions | Not implemented |
| Cross-user/witness corroboration | 0.10 | Raises confidence when independent observers agree | Not implemented |
| **Total** | **1.00** |  |  |

### Suggested decision bands (provisional)
- **0.80–1.00:** Accept automatically (still log/audit).
- **0.50–0.79:** Hold for review / request additional evidence.
- **Below 0.50:** Reject.

These bands are policy defaults and must be calibrated before production use.

---

## 3. Material Processing & Restoration Integrity

### 3.1 Restoration Workflow
All collected materials undergo processing to ensure environmental suitability:

1. **Primary Evaluation:** Materials are inspected for environmental compatibility.
2. **Standardization:** Material is processed for reuse or sustainable disposal, ensuring it cannot negatively impact the ecosystem.
3. **Verification:** Each material batch is tagged with metadata (timestamp, location, type, condition) to track its integration into restoration projects.

### 3.2 Verification Requirements
- **Processing Log:** Each batch is tagged with metadata.
- **Audit Trail:** Documentation of the batch state is required for environmental compliance.
- **Third-Party Witness:** A local restoration stakeholder or project lead verifies the batch to ensure it meets quality standards.

---

## 4. Ecosystem Validation (future)

### 4.1 Hardware Specification
- **Monitoring Camera:** High-resolution sensor module mounted at restoration zones to observe environmental health.
- **Lighting:** Natural or passive illumination for consistent environmental observation.
- **Processing Unit:** Integrated vision inference unit to classify and monitor ecosystem changes.

### 4.2 Monitoring Architecture
Trained models classify ecosystem health indicators:

| Classification | Indicators Used | Confidence Threshold |
|----------------|---------------|---------------------|
| Restored Area | Biodiversity, vegetation density, soil composition | >85% (provisional) |
| Impact Area | Visible environmental stressors | >90% (provisional) |

Confidence thresholds are provisional and must be validated against labeled field data before operational use.

---

## 5. Data Integration (illustrative)

```python
@app.post("/api/v1/monitor_ecosystem")
async def monitor_site(data: SiteData):
    """
    Monitor the health of a restoration zone.
    """
    # 1. Capture environmental metrics
    metrics = await sensor_client.capture_metrics(data.site_id)

    # 2. Vision analysis
    analysis = await restoration_brain_client.analyze_health(data.photo_reference)

    # 3. Log results to the restoration ledger
    await Ledger.commit(data.site_id, "monitoring_update", analysis)

    return {"status": "success", "analysis": analysis}
```

This endpoint is illustrative; it is not implemented in the current API.

---

## 6. Worker Welfare Note
Ensuring material and environmental integrity directly supports the project's worker-welfare keystone by:
- Protecting community health through robust environmental restoration.
- Ensuring sustained project impact through technical excellence.
- Maintaining community trust through verifiable outcomes.
