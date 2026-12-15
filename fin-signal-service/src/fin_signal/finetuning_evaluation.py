"""第 18 課：金融情緒分類基準的輸出解析與指標計算。"""

from collections.abc import Sequence
from typing import TypedDict

SENTIMENT_LABELS = ("BULLISH", "BEARISH", "NEUTRAL")
LABEL_MAPPING = {
    "BULLISH": "BULLISH",
    "POSITIVE": "BULLISH",
    "BEARISH": "BEARISH",
    "NEGATIVE": "BEARISH",
    "NEUTRAL": "NEUTRAL",
}


class PredictionInput(TypedDict):
    expected_label: str
    raw_output: str
    latency_ms: float


class PredictionResult(PredictionInput):
    predicted_label: str | None
    is_correct: bool
    format_error: bool


class EvaluationSummary(TypedDict):
    total: int
    correct: int
    accuracy: float
    macro_f1: float
    f1_by_label: dict[str, float]
    format_error_count: int
    average_latency_ms: float
    results: list[PredictionResult]


def parse_model_label(raw_output: str) -> str | None:
    """使用評估前固定的對應表解析模型輸出。"""
    normalized = raw_output.strip().upper()
    return LABEL_MAPPING.get(normalized)


def evaluate_sentiment_predictions(
    predictions: Sequence[PredictionInput],
) -> EvaluationSummary:
    """計算三分類 Accuracy、各類別 F1、Macro F1 與格式錯誤。"""
    if not predictions:
        raise ValueError("至少需要一筆預測結果")

    results: list[PredictionResult] = []
    for prediction in predictions:
        expected = prediction["expected_label"].strip().upper()
        if expected not in SENTIMENT_LABELS:
            raise ValueError(f"不支援的正確標籤：{expected}")
        predicted = parse_model_label(prediction["raw_output"])
        results.append({
            **prediction,
            "expected_label": expected,
            "predicted_label": predicted,
            "is_correct": predicted == expected,
            "format_error": predicted is None,
        })

    f1_by_label: dict[str, float] = {}
    for label in SENTIMENT_LABELS:
        true_positive = sum(
            result["expected_label"] == label
            and result["predicted_label"] == label
            for result in results
        )
        false_positive = sum(
            result["expected_label"] != label
            and result["predicted_label"] == label
            for result in results
        )
        false_negative = sum(
            result["expected_label"] == label
            and result["predicted_label"] != label
            for result in results
        )
        precision_denominator = true_positive + false_positive
        recall_denominator = true_positive + false_negative
        precision = (
            true_positive / precision_denominator
            if precision_denominator
            else 0.0
        )
        recall = (
            true_positive / recall_denominator if recall_denominator else 0.0
        )
        f1_by_label[label] = (
            2 * precision * recall / (precision + recall)
            if precision + recall
            else 0.0
        )

    correct = sum(result["is_correct"] for result in results)
    return {
        "total": len(results),
        "correct": correct,
        "accuracy": correct / len(results),
        "macro_f1": sum(f1_by_label.values()) / len(SENTIMENT_LABELS),
        "f1_by_label": f1_by_label,
        "format_error_count": sum(result["format_error"] for result in results),
        "average_latency_ms": sum(
            result["latency_ms"] for result in results
        ) / len(results),
        "results": results,
    }
