import json
from pathlib import Path

from src.genie_brain.detection.data_ingestion.riverine_ingest import (
    RiverineAerialWasteIngestor,
    RIVERINE_CLASS_ID_MAP,
    RIVERINE_WASTE_CLASSES,
)


def test_riverine_class_map_is_stable():
    assert RIVERINE_WASTE_CLASSES[0] == "plastic_bottles"
    assert RIVERINE_CLASS_ID_MAP["plastic_bottles"] == 0
    assert len(RIVERINE_WASTE_CLASSES) == len(RIVERINE_CLASS_ID_MAP) == 8


def test_normalize_entry_supports_legacy_and_real_schema(tmp_path):
    ingestor = RiverineAerialWasteIngestor(root_dir=str(tmp_path), output_dir=str(tmp_path / "out"))

    legacy = {"image_path": "img_001.tif", "metadata": {"type_of_visible_objects": "plastic_bags"}}
    normalized = ingestor.normalize_entry(legacy, root_dir=str(tmp_path))
    assert normalized["image_path"] == "img_001.tif"
    assert normalized["metadata"]["type_of_visible_objects"] == "plastic_bags"

    real = {"file_name": "img_002.tif", "categories": ["plastic_bottles", "tires"], "is_candidate_location": 1}
    normalized = ingestor.normalize_entry(real, root_dir=str(tmp_path))
    assert normalized["image_path"].endswith("img_002.tif")
    assert "plastic_bottles" in normalized["metadata"]["type_of_visible_objects"]
    assert normalized["metadata"]["is_candidate_location"] == 1

    assert ingestor.normalize_entry({"nope": True}) is None


def test_filter_riverine_subset_uses_schema_mapping_and_scores(tmp_path, monkeypatch):
    root = tmp_path / "data"
    root.mkdir()
    # Create dummy image files so existence check passes (no rasterio read needed).
    for name in ["a.tif", "b.tif", "c.tif"]:
        (root / name).write_bytes(b"not-a-real-tif")

    metadata = {
        "images": [
            {"file_name": "a.tif", "categories": ["plastic_bags"], "source": "agea_ortophotos"},
            {"file_name": "b.tif", "categories": ["unknown"], "source": "worldview3"},
            {"file_name": "c.tif", "categories": ["tires"], "source": "google_earth"},
        ]
    }

    ingestor = RiverineAerialWasteIngestor(root_dir=str(root), output_dir=str(tmp_path / "out"))

    def fake_score(image_path, entry):
        cats = entry.get("metadata", {}).get("type_of_visible_objects", "")
        if "plastic_bags" in cats:
            return 0.9
        if "tires" in cats:
            return 0.5
        return 0.1

    monkeypatch.setattr(ingestor, "compute_riverine_score", fake_score)

    filtered = ingestor.filter_riverine_subset(metadata, min_score=0.3)
    names = [Path(e["image_path"]).name for e in filtered]
    assert names == ["a.tif", "c.tif"]
    assert all("riverine_score" in e for e in filtered)


def test_filter_riverine_subset_respects_source_preference(tmp_path, monkeypatch):
    root = tmp_path / "data"
    root.mkdir()
    for name in ["a.tif", "b.tif"]:
        (root / name).write_bytes(b"x")

    metadata = {
        "data": [
            {"image_path": str(root / "a.tif"), "metadata": {"type_of_visible_objects": "plastic_bags"}, "source": "worldview3"},
            {"image_path": str(root / "b.tif"), "metadata": {"type_of_visible_objects": "plastic_bags"}, "source": "agea_ortophotos"},
        ]
    }
    ingestor = RiverineAerialWasteIngestor(root_dir=str(root), output_dir=str(tmp_path / "out"))
    monkeypatch.setattr(ingestor, "compute_riverine_score", lambda p, e: 0.8)

    filtered = ingestor.filter_riverine_subset(metadata, min_score=0.3, source_preference="agea_ortophotos")
    assert Path(filtered[0]["image_path"]).name == "b.tif"
