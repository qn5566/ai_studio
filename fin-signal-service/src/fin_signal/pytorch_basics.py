"""PyTorch 核心補課：可執行的小型三分類訓練流程。"""

from collections.abc import Iterable
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

LABELS = ("BULLISH", "BEARISH", "NEUTRAL")


class SentimentClassifier(nn.Module):
    """將每筆資料的四個特徵轉成三個情緒 logits。"""

    def __init__(self) -> None:
        super().__init__()
        self.classifier = nn.Linear(in_features=4, out_features=3)

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        return self.classifier(inputs)


def select_device() -> torch.device:
    """Apple MPS 可用時使用 MPS，其餘環境使用 CPU。"""
    return torch.device("mps" if torch.backends.mps.is_available() else "cpu")


def make_toy_loaders(batch_size: int = 3) -> tuple[DataLoader, DataLoader]:
    """建立可分離的教學資料，三個類別各自突出不同特徵。"""
    train_features = torch.tensor([
        [1.0, 0.1, 0.1, 0.2],
        [0.9, 0.2, 0.1, 0.1],
        [1.1, 0.1, 0.2, 0.0],
        [0.8, 0.1, 0.0, 0.2],
        [0.1, 1.0, 0.1, 0.2],
        [0.2, 0.9, 0.1, 0.1],
        [0.1, 1.1, 0.2, 0.0],
        [0.0, 0.8, 0.1, 0.2],
        [0.1, 0.1, 1.0, 0.2],
        [0.2, 0.1, 0.9, 0.1],
        [0.1, 0.2, 1.1, 0.0],
        [0.0, 0.1, 0.8, 0.2],
    ], dtype=torch.float32)
    train_labels = torch.tensor(
        [0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2],
        dtype=torch.int64,
    )
    validation_features = torch.tensor([
        [0.95, 0.15, 0.10, 0.10],
        [0.85, 0.10, 0.15, 0.15],
        [0.15, 0.95, 0.10, 0.10],
        [0.10, 0.85, 0.15, 0.15],
        [0.15, 0.10, 0.95, 0.10],
        [0.10, 0.15, 0.85, 0.15],
    ], dtype=torch.float32)
    validation_labels = torch.tensor(
        [0, 0, 1, 1, 2, 2],
        dtype=torch.int64,
    )
    generator = torch.Generator().manual_seed(42)
    train_loader = DataLoader(
        TensorDataset(train_features, train_labels),
        batch_size=batch_size,
        shuffle=True,
        generator=generator,
    )
    validation_loader = DataLoader(
        TensorDataset(validation_features, validation_labels),
        batch_size=batch_size,
    )
    return train_loader, validation_loader


def train_classifier(
    model: SentimentClassifier,
    loader: Iterable[tuple[torch.Tensor, torch.Tensor]],
    device: torch.device,
    epochs: int = 40,
    learning_rate: float = 0.05,
) -> list[float]:
    """訓練模型並回傳每個 Epoch 的平均 loss。"""
    model.to(device)
    loss_function = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    epoch_losses: list[float] = []

    for _ in range(epochs):
        model.train()
        total_loss = 0.0
        batch_count = 0
        for inputs, labels in loader:
            inputs = inputs.to(device)
            labels = labels.to(device)

            optimizer.zero_grad()
            logits = model(inputs)
            loss = loss_function(logits, labels)
            loss.backward()
            optimizer.step()

            total_loss += loss.item()
            batch_count += 1
        epoch_losses.append(total_loss / batch_count)
    return epoch_losses


def evaluate_classifier(
    model: SentimentClassifier,
    loader: Iterable[tuple[torch.Tensor, torch.Tensor]],
    device: torch.device,
) -> tuple[float, list[int]]:
    """以 eval 與 no_grad 計算準確率及預測索引。"""
    model.to(device)
    model.eval()
    predictions: list[int] = []
    expected: list[int] = []
    with torch.no_grad():
        for inputs, labels in loader:
            logits = model(inputs.to(device))
            predictions.extend(logits.argmax(dim=1).cpu().tolist())
            expected.extend(labels.tolist())
    correct = sum(
        predicted == label
        for predicted, label in zip(predictions, expected, strict=True)
    )
    return correct / len(expected), predictions


def save_checkpoint(model: SentimentClassifier, path: Path) -> None:
    """只保存模型學到的參數。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), path)


def load_checkpoint(path: Path, device: torch.device) -> SentimentClassifier:
    """以相同架構載入參數並切換到評估模式。"""
    model = SentimentClassifier()
    state_dict = torch.load(path, map_location=device, weights_only=True)
    model.load_state_dict(state_dict)
    model.to(device)
    model.eval()
    return model
