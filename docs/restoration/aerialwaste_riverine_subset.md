# AerialWaste Riverine Subset (Issue #3)

This note defines the **first-pass riverine subset selection** for the [AerialWaste](https://github.com/nahitorres/AerialWaste) dataset (Torres & Fraternali, 2023; Zenodo record `7034381`, versioned files on `12607190`). It supports issue #3 (2.d): identify the best subset of AerialWaste for riverine contexts and propose a `rasterio` ingestion pipeline.

## License / use constraints

- AerialWaste is **CC BY-NC-ND 4.0** plus **Google Earth** terms.
- Non-commercial, no-derivatives. Do not redistribute derived imagery outside those terms.
- The Zenodo record `12162383` is the paper PDF, not the dataset.

## Riverine-relevant target classes

The Darya Genie riverine-waste taxonomy (used by `src/genie_brain/detection/riverine_waste.yaml`):

| ID | Class | Why riverine-relevant |
|---:|---|---|
| 0 | `plastic_bottles` | Common floating/bank litter |
| 1 | `plastic_bags` | Common floating debris, high visual signature |
| 2 | `floating_debris` | Generic floating waste on water surface |
| 3 | `accumulated_waste` | Dump piles near banks/floodplains |
| 4 | `tires` | Durable riverbank dump indicator |
| 5 | `construction_waste` | Illegal dumping near waterways |
| 6 | `metal_scrap` | Scrap dumping near banks |
| 7 | `organic_waste` | Mixed waste piles; verify before labeling |

**AerialWaste schema note:** real AerialWaste uses `images` entries with fields like `file_name`, `categories`, `is_candidate_location` (and has 22 landfill-oriented `Type_of_object` categories). It does **not** provide the repo's legacy `data`/`image_path`/`annotations` shape. A schema-mapping step is required before real training labels can be emitted.

## Selection criteria (first pass)

An image is a candidate for the riverine subset when:

1. **Location/context**: image center intersects a river/bank/floodplain/wetland mask (GeoJSON boundary buffer; default 500 m). If no mask is provided, location is treated as unknown (not auto-rejected).
2. **Visible object/type signal**: metadata categories/type include riverine-relevant waste terms (plastic, tires, debris, construction, scrap, organic/wood where appropriate).
3. **Area type signal**: `metadata.area_type` is riparian/riverbank/floodplain/wetland when available.
4. **Source preference**: prefer `agea_ortophotos` for consistent resolution, then `worldview3`, then `google_earth` (configurable).

`RiverineAerialWasteIngestor.compute_riverine_score()` currently applies a simple heuristic score (location 0.4 + waste type 0.3 + area type 0.3, threshold default 0.3). This is a **triage heuristic**, not a validated classifier.

## Proposed ingestion pipeline (`rasterio`)

Pipeline: `src/genie_brain/detection/data_ingestion/riverine_ingest.py`

1. **Load metadata** from local JSON (`training.json` / mapped metadata). No auto-download.
2. **Normalize schema** (`normalize_entry`) to support real AerialWaste `images` + `file_name` and legacy `data` + `image_path`.
3. **Load river boundaries** (optional GeoJSON) with `geopandas`.
4. **Filter** candidates by riverine score / source preference.
5. **Tile** GeoTIFFs with `rasterio` windows (default 640px) into `images/{train,val,test}`.
6. **Emit labels** only when polygon annotations exist and are mapped to tile-relative YOLO boxes (`utils.generate_yolo_label`). Real AerialWaste metadata currently lacks these annotations; label generation remains a TODO until annotation mapping is available.

## How to run (local, after dataset is obtained legally)

```bash
python -m src.genie_brain.detection.data_ingestion.riverine_ingest
```

Or programmatically:

```python
from src.genie_brain.detection.data_ingestion.riverine_ingest import RiverineAerialWasteIngestor

ingestor = RiverineAerialWasteIngestor(root_dir="data/aerialwaste", output_dir="data/riverine_waste")
summary = ingestor.ingest(
    metadata_path="data/aerialwaste/training.json",
    geojson_path="data/aerialwaste/river_boundaries.geojson",
    min_score=0.3,
)
print(summary)
```

## Next implementation steps

- Map real AerialWaste `categories`/`Type_of_object` to the 8-class riverine taxonomy (or document an explicit subset).
- Add/ingest polygon annotations (AerialWaste does not ship YOLO labels in `training.json`).
- Validate river-boundary GeoJSON against target AOIs (Lyari basin / selected India river).
- Add rasterio-backed integration tests with tiny synthetic GeoTIFF fixtures.
