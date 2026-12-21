import yaml
from pathlib import Path


def test_riverine_waste_yaml_structure():
    y = yaml.safe_load(Path("src/genie_brain/detection/riverine_waste.yaml").read_text())
    assert y["nc"] == 8
    assert len(y["names"]) == 8
    assert y["names"][0] == "plastic_bottles"
    assert y["names"][7] == "organic_waste"
    assert y["train"] == "images/train"
    assert y["val"] == "images/val"
    assert y["test"] == "images/test"
