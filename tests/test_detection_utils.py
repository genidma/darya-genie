from src.genie_brain.detection.utils import split_train_val_test


def test_split_train_val_test_is_deterministic():
    files = [f"img_{i}.tif" for i in range(10)]
    a = split_train_val_test(files, train_ratio=0.7, val_ratio=0.15, seed=42)
    b = split_train_val_test(files, train_ratio=0.7, val_ratio=0.15, seed=42)
    assert a == b
    assert len(a["train"]) == 7
    assert len(a["val"]) == 1
    assert len(a["test"]) == 2
    assert sorted(a["train"] + a["val"] + a["test"]) == sorted(files)


def test_split_handles_empty():
    assert split_train_val_test([]) == {"train": [], "val": [], "test": []}
