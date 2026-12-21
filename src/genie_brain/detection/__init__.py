"""Detection package.

Heavy dependencies (rasterio, geopandas, torch, etc.) are imported lazily so
lightweight helpers/constants can be imported without the full geospatial stack.
"""

__all__ = [
    "tile_image",
    "analyze_multispectral",
    "river_health_assessment",
    "compute_ndvi",
    "compute_ndwi",
    "RiverineAerialWasteIngestor",
]


def __getattr__(name):
    if name == "tile_image":
        from .tile_satellite_image import tile_image
        return tile_image
    if name in {"analyze_multispectral", "river_health_assessment", "compute_ndvi", "compute_ndwi"}:
        from .spectral_analysis import (
            analyze_multispectral,
            river_health_assessment,
            compute_ndvi,
            compute_ndwi,
        )
        return {
            "analyze_multispectral": analyze_multispectral,
            "river_health_assessment": river_health_assessment,
            "compute_ndvi": compute_ndvi,
            "compute_ndwi": compute_ndwi,
        }[name]
    if name == "RiverineAerialWasteIngestor":
        from .data_ingestion.riverine_ingest import RiverineAerialWasteIngestor
        return RiverineAerialWasteIngestor
    raise AttributeError(name)
