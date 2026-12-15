"""第 17 課：建立分層標籤抽查樣本並彙整人工審核結果。"""

from collections import Counter
from collections.abc import Mapping, Sequence
from random import Random
from typing import Any

DEFAULT_AUDIT_COUNTS = {
    "bearish": 34,
    "bullish": 33,
    "neutral": 33,
}


def build_stratified_audit_sample(
    rows: Sequence[Mapping[str, Any]],
    counts: Mapping[str, int] | None = None,
    seed: int = 17,
) -> list[dict[str, Any]]:
    """依原始標籤抽樣，加入人工標註所需的空白欄位。"""
    requested = dict(counts or DEFAULT_AUDIT_COUNTS)
    pools: dict[str, list[tuple[int, Mapping[str, Any]]]] = {
        label: [] for label in requested
    }
    for source_index, row in enumerate(rows):
        label = str(row.get("label", "")).lower()
        if label in pools:
            pools[label].append((source_index, row))

    shortages = {
        label: count - len(pools[label])
        for label, count in requested.items()
        if len(pools[label]) < count
    }
    if shortages:
        details = ", ".join(
            f"{label} 缺 {missing} 筆" for label, missing in shortages.items()
        )
        raise ValueError(f"分層抽樣資料不足：{details}")

    random = Random(seed)
    sample: list[dict[str, Any]] = []
    for label, count in requested.items():
        selected = random.sample(pools[label], count)
        for source_index, row in selected:
            sample.append({
                "source_split": row.get("source_split", ""),
                "source_index": row.get("source_index", source_index),
                "text": row.get("text", ""),
                "time": row.get("time", ""),
                "original_label": label,
                "human_label": "",
                "agrees": "",
                "review_reason": "",
            })
    random.shuffle(sample)
    return sample


def summarize_label_audit(
    audit_rows: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """統計已完成審核資料的各類別一致率。"""
    reviewed = [row for row in audit_rows if row.get("human_label")]
    label_totals = Counter(str(row["original_label"]) for row in reviewed)
    label_agreements = Counter(
        str(row["original_label"])
        for row in reviewed
        if row["human_label"] == row["original_label"]
    )
    agreement_by_label = {
        label: label_agreements[label] / total
        for label, total in label_totals.items()
    }
    total_agreements = sum(label_agreements.values())
    return {
        "reviewed_count": len(reviewed),
        "agreement_count": total_agreements,
        "raw_agreement": (
            total_agreements / len(reviewed) if reviewed else None
        ),
        "agreement_by_label": agreement_by_label,
    }
