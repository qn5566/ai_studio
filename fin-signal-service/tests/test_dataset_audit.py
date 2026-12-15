"""第 17 課測試：分層抽樣與人工標籤審核彙整。"""

from collections import Counter

import pytest

from fin_signal.dataset_audit import (
    build_stratified_audit_sample,
    summarize_label_audit,
)


def make_rows():
    rows = []
    for label, count in (("bearish", 40), ("bullish", 40), ("neutral", 40)):
        rows.extend(
            {
                "text": f"{label} example {index}",
                "time": f"202601{index + 1:02d}T000000",
                "label": label,
            }
            for index in range(count)
        )
    return rows


def test_build_stratified_audit_sample_is_balanced_and_reproducible():
    rows = make_rows()

    first = build_stratified_audit_sample(rows, seed=7)
    second = build_stratified_audit_sample(rows, seed=7)

    assert first == second
    assert len(first) == 100
    assert Counter(row["original_label"] for row in first) == {
        "bearish": 34,
        "bullish": 33,
        "neutral": 33,
    }
    assert all(row["human_label"] == "" for row in first)
    assert all(row["agrees"] == "" for row in first)
    assert all(row["review_reason"] == "" for row in first)


def test_build_stratified_audit_sample_preserves_source_location():
    rows = make_rows()
    rows[0]["source_split"] = "train"
    rows[0]["source_index"] = 987

    sample = build_stratified_audit_sample(
        rows,
        counts={"bearish": 40, "bullish": 40, "neutral": 40},
        seed=7,
    )

    preserved = next(row for row in sample if row["text"] == "bearish example 0")
    assert preserved["source_split"] == "train"
    assert preserved["source_index"] == 987


def test_build_stratified_audit_sample_rejects_missing_class_rows():
    rows = [row for row in make_rows() if row["label"] != "bearish"]

    with pytest.raises(ValueError, match="bearish 缺 34 筆"):
        build_stratified_audit_sample(rows)


def test_summarize_label_audit_reports_per_class_agreement():
    rows = [
        {"original_label": "bearish", "human_label": "bearish"},
        {"original_label": "bearish", "human_label": "neutral"},
        {"original_label": "bullish", "human_label": "bullish"},
        {"original_label": "neutral", "human_label": ""},
    ]

    summary = summarize_label_audit(rows)

    assert summary == {
        "reviewed_count": 3,
        "agreement_count": 2,
        "raw_agreement": pytest.approx(2 / 3),
        "agreement_by_label": {
            "bearish": 0.5,
            "bullish": 1.0,
        },
    }


def test_summarize_label_audit_handles_no_completed_reviews():
    summary = summarize_label_audit([
        {"original_label": "bearish", "human_label": ""}
    ])

    assert summary == {
        "reviewed_count": 0,
        "agreement_count": 0,
        "raw_agreement": None,
        "agreement_by_label": {},
    }
