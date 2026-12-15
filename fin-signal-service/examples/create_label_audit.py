"""從 Hugging Face rows API 建立本機 100 筆分層標籤審核 CSV。"""

import argparse
import csv
import json
import random
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from fin_signal.dataset_audit import (
    DEFAULT_AUDIT_COUNTS,
    build_stratified_audit_sample,
)

DATASET = "zhihangliu/alphavantage_financial_sentiment_news"
CONFIG = "default"
PAGE_SIZE = 100
SPLIT_SIZES = {"train": 16_000, "validation": 4_000}


def fetch_page(split: str, offset: int) -> list[dict]:
    query = urlencode({
        "dataset": DATASET,
        "config": CONFIG,
        "split": split,
        "offset": offset,
        "length": PAGE_SIZE,
    })
    url = f"https://datasets-server.huggingface.co/rows?{query}"
    with urlopen(url, timeout=30) as response:  # noqa: S310
        payload = json.load(response)
    return [
        {
            **item["row"],
            "source_split": split,
            "source_index": item["row_idx"],
        }
        for item in payload["rows"]
    ]


def collect_candidate_rows(seed: int) -> list[dict]:
    pages = [
        (split, offset)
        for split, size in SPLIT_SIZES.items()
        for offset in range(0, size, PAGE_SIZE)
    ]
    random.Random(seed).shuffle(pages)
    rows: list[dict] = []
    counts: Counter[str] = Counter()
    for split, offset in pages:
        page = fetch_page(split, offset)
        rows.extend(page)
        counts.update(str(row["label"]).lower() for row in page)
        if all(counts[label] >= count for label, count in DEFAULT_AUDIT_COUNTS.items()):
            return rows
    raise RuntimeError("完整資料集仍不足以建立指定的分層抽樣")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/audits/alpha_label_audit.csv"),
    )
    parser.add_argument("--seed", type=int, default=17)
    args = parser.parse_args()

    candidates = collect_candidate_rows(args.seed)
    sample = build_stratified_audit_sample(candidates, seed=args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8-sig", newline="") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=sample[0].keys())
        writer.writeheader()
        writer.writerows(sample)
    print(f"已建立 {len(sample)} 筆審核資料：{args.output}")


if __name__ == "__main__":
    main()
