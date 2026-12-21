from src.genie_brain.detection.train_yolo import train_riverine_waste, evaluate_yolo, main


def test_train_yolo_exports():
    assert callable(train_riverine_waste)
    assert callable(evaluate_yolo)
    assert callable(main)
