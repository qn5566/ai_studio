"""PyTorch 核心補課測試：訓練、驗證與 checkpoint。"""

import pytest

torch = pytest.importorskip("torch")

from fin_signal.pytorch_basics import (  # noqa: E402
    SentimentClassifier,
    evaluate_classifier,
    load_checkpoint,
    make_toy_loaders,
    save_checkpoint,
    train_classifier,
)


def test_small_classifier_trains_and_checkpoint_round_trips(tmp_path):
    torch.manual_seed(42)
    device = torch.device("cpu")
    train_loader, validation_loader = make_toy_loaders()
    model = SentimentClassifier()

    losses = train_classifier(model, train_loader, device)
    accuracy, predictions = evaluate_classifier(model, validation_loader, device)
    checkpoint = tmp_path / "classifier.pt"
    save_checkpoint(model, checkpoint)
    restored = load_checkpoint(checkpoint, device)
    restored_accuracy, restored_predictions = evaluate_classifier(
        restored, validation_loader, device
    )

    assert losses[-1] < losses[0]
    assert accuracy == 1.0
    assert restored_accuracy == accuracy
    assert restored_predictions == predictions
