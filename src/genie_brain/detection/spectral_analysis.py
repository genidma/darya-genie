"""
Spectral Analysis Module for Darya Genie.
Computes vegetation/water indices (NDVI, NDWI) from multispectral and Sentinel-2 imagery
to support pollution detection and river health assessment.
"""

from typing import Optional, Literal

import numpy as np


def _lazy_import_rasterio():
    import rasterio
    return rasterio


def compute_ndvi(red_band: np.ndarray, nir_band: np.ndarray) -> np.ndarray:
    """Compute Normalized Difference Vegetation Index."""
    denom = red_band.astype(np.float32) + nir_band.astype(np.float32)
    denom = np.where(denom == 0, 1e-10, denom)
    return (nir_band.astype(np.float32) - red_band.astype(np.float32)) / denom


def compute_ndwi(
    green_band: np.ndarray, nir_band: np.ndarray
) -> np.ndarray:
    """Compute Normalized Difference Water Index (McFeeters)."""
    denom = green_band.astype(np.float32) + nir_band.astype(np.float32)
    denom = np.where(denom == 0, 1e-10, denom)
    return (green_band.astype(np.float32) - nir_band.astype(np.float32)) / denom


def compute_mndwi(
    green_band: np.ndarray, swir_band: np.ndarray
) -> np.ndarray:
    """Compute Modified NDWI (Xu) using SWIR; useful for turbid/urban water."""
    denom = green_band.astype(np.float32) + swir_band.astype(np.float32)
    denom = np.where(denom == 0, 1e-10, denom)
    return (green_band.astype(np.float32) - swir_band.astype(np.float32)) / denom


# Backward-compatible alias used by existing code.
compute_awi = compute_mndwi


def compute_ndbi(
    swir1_band: np.ndarray, nir_band: np.ndarray
) -> np.ndarray:
    """Compute Normalized Difference Built-up Index (SWIR1, NIR)."""
    denom = swir1_band.astype(np.float32) + nir_band.astype(np.float32)
    denom = np.where(denom == 0, 1e-10, denom)
    return (swir1_band.astype(np.float32) - nir_band.astype(np.float32)) / denom


def get_sentinel2_band_indices(sensor: Literal["S2L1C", "S2L2A"] = "S2L1C") -> dict[str, int]:
    """Return zero-based band indices for common Sentinel-2 stack layouts.

    Note: real Sentinel-2 products vary by processing level/resolution. Callers
    should verify band order for their specific raster stack.
    """
    # Default assumes a 10-band stack ordered: B2,B3,B4,B5,B6,B7,B8,B8A,B11,B12.
    return {
        "B2": 0,   # Blue
        "B3": 1,   # Green
        "B4": 2,   # Red
        "B5": 3,   # Red Edge 1
        "B6": 4,   # Red Edge 2
        "B7": 5,   # Red Edge 3
        "B8": 6,   # NIR
        "B8A": 7,  # Narrow NIR
        "B11": 8,  # SWIR1
        "B12": 9,  # SWIR2
    }


def analyze_multispectral(
    image_path: str,
    indices: list[str] | None = None,
    sensor: Literal["S2L1C", "S2L2A"] = "S2L1C",
    output_dir: Optional[str] = None,
) -> dict[str, np.ndarray]:
    if indices is None:
        indices = ["ndvi", "ndwi", "mndwi", "ndbi"]

    rasterio = _lazy_import_rasterio()
    band_map = get_sentinel2_band_indices(sensor)
    results: dict[str, np.ndarray] = {}

    with rasterio.open(image_path) as src:
        bands = src.read()
        profile = src.profile.copy()

    def band(name: str) -> Optional[np.ndarray]:
        idx = band_map.get(name)
        if idx is None or idx >= len(bands):
            return None
        return bands[idx].astype(np.float32)

    b3 = band("B3")
    b4 = band("B4")
    b8 = band("B8")
    b11 = band("B11")
    b12 = band("B12")

    if "ndvi" in indices and b8 is not None and b4 is not None:
        results["ndvi"] = compute_ndvi(b4, b8)
    if "ndwi" in indices and b3 is not None and b8 is not None:
        results["ndwi"] = compute_ndwi(b3, b8)
    if "mndwi" in indices and b3 is not None and b11 is not None:
        results["mndwi"] = compute_mndwi(b3, b11)
    if "awi" in indices and b3 is not None and b11 is not None:
        results["awi"] = compute_awi(b3, b11)
    if "ndbi" in indices and b11 is not None and b8 is not None:
        results["ndbi"] = compute_ndbi(b11, b8)

    if output_dir:
        import os
        os.makedirs(output_dir, exist_ok=True)
        for name, arr in results.items():
            out_profile = profile.copy()
            out_profile.update({"count": 1, "dtype": "float32"})
            out_path = os.path.join(output_dir, f"{name}.tif")
            with rasterio.open(out_path, "w", **out_profile) as dst:
                dst.write(arr.astype(np.float32), 1)

    return results


def river_health_assessment(
    image_path: str, sensor: Literal["S2L1C", "S2L2A"] = "S2L1C"
) -> dict[str, dict[str, float | str]]:
    """Return simple summary stats for key indices.

    This is a lightweight heuristic, not a validated water-quality model.
    """
    results = analyze_multispectral(image_path, indices=["ndvi", "ndwi", "mndwi"], sensor=sensor)
    assessment: dict[str, dict[str, float | str]] = {}
    for name, arr in results.items():
        arr_clean = arr[np.isfinite(arr)]
        if arr_clean.size == 0:
            assessment[name] = {"mean": float("nan"), "std": float("nan"), "trend": "unknown"}
            continue
        mean_val = float(np.mean(arr_clean))
        std_val = float(np.std(arr_clean))
        if name in {"ndwi", "mndwi"}:
            trend = "water-present" if mean_val > 0 else "low-water-signal"
        else:
            trend = "healthy" if mean_val > 0.2 else "degraded"
        assessment[name] = {"mean": mean_val, "std": std_val, "trend": trend}
    return assessment


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python spectral_analysis.py <image_path>")
        sys.exit(1)
    result = analyze_multispectral(sys.argv[1], output_dir="./spectral_output")
    print(f"Computed indices: {list(result.keys())}")
