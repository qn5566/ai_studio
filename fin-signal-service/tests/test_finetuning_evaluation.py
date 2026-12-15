"""第 18 課測試：基準分類輸出解析與 Macro F1。"""

import pytest

from fin_signal.finetuning_evaluation import (
    evaluate_sentiment_predictions,
    parse_model_label,
)


@pytest.mark.parametrize(
    ("raw_output", "expected"),
    [
        (" bullish ", "BULLISH"),
        ("POSITIVE", "BULLISH"),
        ("negative", "BEARISH"),
        ("NEUTRAL", "NEUTRAL"),
        ("I think it is bullish", None),
        ("", None),
    ],
)
def test_parse_model_label_uses_fixed_mapping(raw_output, expected):
    assert parse_model_label(raw_output) == expected


def test_evaluate_sentiment_predictions_reports_metrics_and_raw_outputs():
    predictions = [
        {"expected_label": "BULLISH", "raw_output": "positive", "latency_ms": 10},
        {"expected_label": "BEARISH", "raw_output": "negative", "latency_ms": 20},
        {
            "expected_label": "NEUTRAL",
            "raw_output": "I think it is neutral",
            "latency_ms": 30,
        },
        {"expected_label": "BULLISH", "raw_output": "neutral", "latency_ms": 40},
    ]

    summary = evaluate_sentiment_predictions(predictions)

    assert summary["total"] == 4
    assert summary["correct"] == 2
    assert summary["accuracy"] == 0.5
    assert summary["f1_by_label"] == pytest.approx({
        "BULLISH": 2 / 3,
        "BEARISH": 1.0,
        "NEUTRAL": 0.0,
    })
    assert summary["macro_f1"] == pytest.approx(5 / 9)
    assert summary["format_error_count"] == 1
    assert summary["average_latency_ms"] == 25
    assert summary["results"][0]["raw_output"] == "positive"
    assert summary["results"][2]["predicted_label"] is None


def test_evaluate_sentiment_predictions_requires_cases():
    with pytest.raises(ValueError, match="至少需要一筆"):
        evaluate_sentiment_predictions([])


def test_evaluate_sentiment_predictions_rejects_unknown_expected_label():
    with pytest.raises(ValueError, match="UNKNOWN"):
        evaluate_sentiment_predictions([
            {"expected_label": "UNKNOWN", "raw_output": "neutral", "latency_ms": 1}
        ])
