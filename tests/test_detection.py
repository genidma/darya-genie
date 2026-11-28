"""Synthetic, no-network tests for the satellite detection pipeline."""
import json

import numpy as np
import rasterio
from rasterio.transform import from_origin

from src.genie_brain.detection.tile_satellite_image import tile_image, tile_with_labels
from src.genie_brain.detection.spectral_analysis import (
    compute_ndvi,
    compute_ndwi,
    compute_awi,
    compute_ndbi,
    analyze_multispectral,
    get_sentinel2_band_indices,
)


def _make_synthetic_geotiff(path, h=100, w=100, count=10):
    rng = np.random.default_rng(0)
    base = rng.integers(100, 2000, size=(h, w)).astype("uint16")
    arr = np.stack([(base + i * 10).astype("uint16") for i in range(count)])
    profile = dict(
        driver="GTiff", height=h, width=w, count=count, dtype="uint16",
        crs="EPSG:4326", transform=from_origin(66.9, 24.9, 0.0001, 0.0001),
    )
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(arr)
    return path


def test_tile_image_synthetic(tmp_path):
    src = _make_synthetic_geotiff(tmp_path / "syn.tif")
    out = tmp_path / "tiles"
    stats = tile_image(str(src), str(out), tile_size=32, overlap=0.1)
    assert stats["tiles_written"] == 16
    assert len(list(out.glob("*.tif"))) == 16
    assert stats["rows"] == 4 and stats["cols"] == 4


def test_tile_with_labels_synthetic(tmp_path):
    src = _make_synthetic_geotiff(tmp_path / "syn.tif")
    gj = tmp_path / "labels.geojson"
    gj.write_text(json.dumps({
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [[
                [66.9005, 24.8990], [66.9010, 24.8990], [66.9010, 24.8995],
                [66.9005, 24.8995], [66.9005, 24.8990]]]},
            "properties": {},
        }],
    }))
    out = tmp_path / "tiles_labeled"
    stats = tile_with_labels(str(src), str(out), label_geojson=str(gj), tile_size=32, overlap=0.1)
    assert stats["tiles_written"] == 16
    assert stats["tiles_with_labels"] >= 1
    assert stats["total_labels"] >= 1


def test_spectral_indices_synthetic(tmp_path):
    src = _make_synthetic_geotiff(tmp_path / "syn.tif")
    with rasterio.open(src) as s:
        B = {n: s.read(i + 1).astype("float32") for n, i in get_sentinel2_band_indices("S2L2A").items()}
    for idx in (
        compute_ndvi(B["B4"], B["B8"]),
        compute_ndwi(B["B3"], B["B8"]),
        compute_awi(B["B3"], B["B11"]),
        compute_ndbi(B["B11"], B["B12"]),
    ):
        assert idx.shape == (100, 100)
        assert np.isfinite(idx).all()
        assert idx.min() >= -1.0001 and idx.max() <= 1.0001
    res = analyze_multispectral(str(src), sensor="S2L2A")
    assert set(res.keys()) == {"awi", "ndbi", "ndvi", "ndwi"}
