from pathlib import Path

import pytest

from src.genie_brain.detection.tile_satellite_image import tile_image


def test_tile_image_missing_file_raises_before_rasterio_import():
    with pytest.raises(FileNotFoundError):
        tile_image("nope/does-not-exist.tif", "out")
