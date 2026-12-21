import os
from pathlib import Path
from typing import Optional


def _lazy_import_np_rasterio():
    import numpy as np
    import rasterio
    return np, rasterio


def ensure_directory(path: str) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def validate_geotiff(image_path: str) -> dict:
    _, rasterio = _lazy_import_np_rasterio()
    with rasterio.open(image_path) as src:
        info = {
            "path": image_path,
            "width": src.width,
            "height": src.height,
            "count": src.count,
            "crs": str(src.crs) if src.crs else None,
            "bounds": src.bounds,
            "driver": src.driver,
            "dtype": src.dtypes[0] if src.dtypes else None,
        }
    return info


def split_train_val_test(
    image_paths: list[str],
    train_ratio: float = 0.7,
    val_ratio: float = 0.15,
    seed: int = 42,
) -> dict[str, list[str]]:
    import random
    rng = random.Random(seed)  # nosec B311 - deterministic train/val split, not security
    shuffled = image_paths.copy()
    rng.shuffle(shuffled)
    n = len(shuffled)
    n_train = int(n * train_ratio)
    n_val = int(n * val_ratio)
    return {
        "train": shuffled[:n_train],
        "val": shuffled[n_train : n_train + n_val],
        "test": shuffled[n_train + n_val :],
    }


def generate_yolo_label(
    tile_path: str,
    annotations: list[dict],
    output_dir: str,
    class_id_map: dict[str, int],
) -> Optional[str]:
    """Write a YOLO label file for a tile.

    Converts CRS-space polygons to TILE-RELATIVE PIXELS via the tile's
    geotransform (`~src.transform`), normalizes by tile width/height, and
    clips to [0,1]. Returns None if nothing valid.

    Honest note: requires polygon annotations in the tile's CRS; real
    AerialWaste `training.json` does NOT carry `annotations`, so no labels
    are emitted from it (schema mapping + source annotations still needed).
    """
    if not annotations:
        return None
    _, rasterio = _lazy_import_np_rasterio()
    label_lines = []
    with rasterio.open(tile_path) as src:
        tile_w = src.width
        tile_h = src.height
        inv = ~src.transform  # CRS -> pixel
        for ann in annotations:
            geom = ann.get("geometry", {})
            if geom.get("type") != "Polygon":
                continue
            coords = geom.get("coordinates", [[]])[0]
            if len(coords) < 4:
                continue
            pxs, pys = [], []
            for c in coords:
                px, py = inv * (c[0], c[1])  # tile-relative pixel
                pxs.append(px)
                pys.append(py)
            minx, maxx = min(pxs), max(pxs)
            miny, maxy = min(pys), max(pys)
            cx = (minx + maxx) / 2.0
            cy = (miny + maxy) / 2.0
            w = maxx - minx
            h = maxy - miny
            class_name = ann.get("properties", {}).get("class", "unknown")
            class_id = class_id_map.get(class_name, 0)
            x_norm = max(0.0, min(1.0, cx / tile_w))
            y_norm = max(0.0, min(1.0, cy / tile_h))
            w_norm = max(0.0, min(1.0, w / tile_w))
            h_norm = max(0.0, min(1.0, h / tile_h))
            label_lines.append(f"{class_id} {x_norm:.6f} {y_norm:.6f} {w_norm:.6f} {h_norm:.6f}")
    if not label_lines:
        return None
    os.makedirs(output_dir, exist_ok=True)
    label_path = os.path.join(output_dir, Path(tile_path).stem + ".txt")
    with open(label_path, "w") as f:
        f.write("\n".join(label_lines))
    return label_path


def compute_raster_stats(image_path: str) -> dict:
    np, rasterio = _lazy_import_np_rasterio()
    with rasterio.open(image_path) as src:
        arr = src.read()
        stats = {
            "shape": arr.shape,
            "dtype": str(arr.dtype),
            "min": float(np.nanmin(arr)),
            "max": float(np.nanmax(arr)),
            "mean": float(np.nanmean(arr)),
            "std": float(np.nanstd(arr)),
        }
    return stats
