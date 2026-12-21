import numpy as np

from src.genie_brain.detection.spectral_analysis import (
    compute_ndvi,
    compute_ndwi,
    compute_mndwi,
    compute_ndbi,
    get_sentinel2_band_indices,
)


def test_ndvi_basic():
    red = np.array([[100, 100]], dtype=np.float32)
    nir = np.array([[200, 50]], dtype=np.float32)
    ndvi = compute_ndvi(red, nir)
    assert np.allclose(ndvi[0, 0], (200 - 100) / (200 + 100))
    assert ndvi[0, 1] < 0


def test_ndwi_basic():
    green = np.array([[200, 50]], dtype=np.float32)
    nir = np.array([[100, 100]], dtype=np.float32)
    ndwi = compute_ndwi(green, nir)
    assert np.allclose(ndwi[0, 0], (200 - 100) / (200 + 100))
    assert ndwi[0, 1] < 0


def test_mndwi_basic():
    green = np.array([[200]], dtype=np.float32)
    swir = np.array([[50]], dtype=np.float32)
    mndwi = compute_mndwi(green, swir)
    assert np.allclose(mndwi[0, 0], (200 - 50) / (200 + 50))


def test_ndbi_basic():
    swir1 = np.array([[200]], dtype=np.float32)
    nir = np.array([[50]], dtype=np.float32)
    ndbi = compute_ndbi(swir1, nir)
    assert np.allclose(ndbi[0, 0], (200 - 50) / (200 + 50))


def test_zero_denom_does_not_nan():
    arr = np.zeros((2, 2), dtype=np.float32)
    for fn in (compute_ndvi, compute_ndwi, compute_mndwi, compute_ndbi):
        out = fn(arr, arr)
        assert np.isfinite(out).all()


def test_sentinel2_band_indices():
    m = get_sentinel2_band_indices("S2L1C")
    assert m["B4"] == 2  # red
    assert m["B8"] == 6  # nir
    assert m["B11"] == 8  # swir1
