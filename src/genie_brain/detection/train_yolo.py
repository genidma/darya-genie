"""Train/evaluate a YOLOv8 model for riverine waste detection.

Example:
  python -m src.genie_brain.detection.train_yolo --data riverine_waste.yaml --model yolov8n.pt
"""

from __future__ import annotations

import argparse


def train_riverine_waste(
    model_path: str = "yolov8n.pt",
    data_yaml: str = "riverine_waste.yaml",
    epochs: int = 50,
    imgsz: int = 640,
    batch: int = 16,
    patience: int = 50,
    device: str = "cpu",  # no GPU on CPU-only machines; pass "0" for CUDA
    project: str = "runs/detect",
    name: str = "riverine_waste",
    pretrained: bool = True,
):
    from ultralytics import YOLO

    model = YOLO(model_path)

    train_kwargs = dict(
        data=data_yaml,
        epochs=epochs,
        imgsz=imgsz,
        batch=batch,
        patience=patience,
        device=device,
        project=project,
        name=name,
    )
    if not pretrained:
        model = YOLO("yolov8n.yaml")
        train_kwargs["pretrained"] = False

    model.train(**train_kwargs)
    return model


def evaluate_yolo(
    model_path: str = "runs/detect/riverine_waste/weights/best.pt",
    data_yaml: str = "riverine_waste.yaml",
    imgsz: int = 640,
    batch: int = 16,
):
    from ultralytics import YOLO

    model = YOLO(model_path)
    metrics = model.val(data=data_yaml, imgsz=imgsz, batch=batch)
    return {
        "box_ap50": float(metrics.box.ap50),
        "box_ap50_95": float(metrics.box.ap),
        "fitness": float(metrics.fitness),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Train/evaluate YOLOv8 for riverine waste detection")
    sub = parser.add_subparsers(dest="command", required=True)

    train = sub.add_parser("train", help="Train model")
    train.add_argument("--model", default="yolov8n.pt")
    train.add_argument("--data", default="riverine_waste.yaml")
    train.add_argument("--epochs", type=int, default=50)
    train.add_argument("--imgsz", type=int, default=640)
    train.add_argument("--batch", type=int, default=16)
    train.add_argument("--patience", type=int, default=50)
    train.add_argument("--device", default="cpu")
    train.add_argument("--project", default="runs/detect")
    train.add_argument("--name", default="riverine_waste")
    train.add_argument("--no-pretrained", action="store_true")

    evaluate = sub.add_parser("eval", help="Evaluate trained model")
    evaluate.add_argument("--model", default="runs/detect/riverine_waste/weights/best.pt")
    evaluate.add_argument("--data", default="riverine_waste.yaml")
    evaluate.add_argument("--imgsz", type=int, default=640)
    evaluate.add_argument("--batch", type=int, default=16)

    args = parser.parse_args(argv)
    if args.command == "train":
        train_riverine_waste(
            model_path=args.model,
            data_yaml=args.data,
            epochs=args.epochs,
            imgsz=args.imgsz,
            batch=args.batch,
            patience=args.patience,
            device=args.device,
            project=args.project,
            name=args.name,
            pretrained=not args.no_pretrained,
        )
        print("Training complete.")
        return 0

    results = evaluate_yolo(
        model_path=args.model,
        data_yaml=args.data,
        imgsz=args.imgsz,
        batch=args.batch,
    )
    print(f"Evaluation results: {results}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
