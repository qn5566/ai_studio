"""執行 PyTorch 小型三分類訓練、驗證與 checkpoint round trip。"""

import argparse
from pathlib import Path

import torch

from fin_signal.pytorch_basics import (
    LABELS,
    SentimentClassifier,
    evaluate_classifier,
    load_checkpoint,
    make_toy_loaders,
    save_checkpoint,
    select_device,
    train_classifier,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--checkpoint",
        type=Path,
        default=Path("runtime-data/sentiment_classifier.pt"),
    )
    args = parser.parse_args()

    torch.manual_seed(42)
    device = select_device()
    train_loader, validation_loader = make_toy_loaders()
    model = SentimentClassifier()
    losses = train_classifier(model, train_loader, device)
    accuracy, predictions = evaluate_classifier(model, validation_loader, device)
    save_checkpoint(model, args.checkpoint)
    restored = load_checkpoint(args.checkpoint, device)
    restored_accuracy, restored_predictions = evaluate_classifier(
        restored, validation_loader, device
    )

    print(f"device={device}")
    print(f"loss={losses[0]:.4f} -> {losses[-1]:.4f}")
    print(f"validation_accuracy={accuracy:.2%}")
    print(f"predictions={[LABELS[index] for index in predictions]}")
    print(f"checkpoint={args.checkpoint}")
    print(f"restored_accuracy={restored_accuracy:.2%}")
    print(f"restored_predictions_match={restored_predictions == predictions}")


if __name__ == "__main__":
    main()
