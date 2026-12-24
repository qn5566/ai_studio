"""第 18～19 課：Qwen2.5-0.5B-Instruct 基準評估與 LoRA 微調腳本。

同時支援：
1. 本機 CPU / Apple MPS 小規模煙霧測試（--dataset-source synthetic_smoke）
2. Google Colab 免費 T4 GPU 完整微調（--dataset-source huggingface --max-samples 2000）

安裝所需套件：
    pip install torch transformers peft datasets accelerate
"""

from __future__ import annotations

import argparse
import json
import platform
import random
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fin_signal.finetuning_evaluation import (
    PredictionInput,
    evaluate_sentiment_predictions,
)

PROMPT_VERSION = "sentiment-v1"
PROMPT_TEMPLATE = (
    "Classify the financial news sentiment into exactly one label: "
    "BULLISH, BEARISH, or NEUTRAL.\n"
    "Respond with ONLY the single label word and nothing else.\n\n"
    "News: {text}\n"
    "Label:"
)

SYNTHETIC_SAMPLES: list[dict[str, str]] = [
    {
        "text": "TSMC Q4 revenue surged 29% YoY, beating estimates on AI demand.",
        "label": "BULLISH",
    },
    {
        "text": "NVIDIA raised full-year guidance as datacenter orders hit a record.",
        "label": "BULLISH",
    },
    {
        "text": "Apple announced a $110B buyback and stronger services margin.",
        "label": "BULLISH",
    },
    {
        "text": "Microsoft cloud revenue jumped 23%, beating consensus forecasts.",
        "label": "BULLISH",
    },
    {
        "text": "Chipmaker slashed Q3 revenue outlook amid weak smartphone demand.",
        "label": "BEARISH",
    },
    {
        "text": "Regulators opened an antitrust probe; shares plunged 9% after hours.",
        "label": "BEARISH",
    },
    {
        "text": "Automaker missed EPS estimates and warned of shrinking gross margins.",
        "label": "BEARISH",
    },
    {
        "text": "Bank reported rising loan defaults and cut its annual profit outlook.",
        "label": "BEARISH",
    },
    {
        "text": "Company scheduled its annual shareholder meeting for next Tuesday.",
        "label": "NEUTRAL",
    },
    {
        "text": "Quarterly revenue matched consensus with unchanged annual guidance.",
        "label": "NEUTRAL",
    },
    {
        "text": "The firm appointed a new independent director to its audit committee.",
        "label": "NEUTRAL",
    },
    {
        "text": "Trading volume stayed steady ahead of next week's central bank notes.",
        "label": "NEUTRAL",
    },
]


def format_prompt(text: str) -> str:
    return PROMPT_TEMPLATE.format(text=text.strip())


def normalize_hf_label(raw_label: Any) -> str | None:
    mapping = {
        "BULLISH": "BULLISH",
        "POSITIVE": "BULLISH",
        "SOMEWHAT-BULLISH": "BULLISH",
        "BEARISH": "BEARISH",
        "NEGATIVE": "BEARISH",
        "SOMEWHAT-BEARISH": "BEARISH",
        "NEUTRAL": "NEUTRAL",
    }
    if raw_label is None:
        return None
    return mapping.get(str(raw_label).strip().upper())


def load_splits(
    source: str,
    dataset_name: str,
    max_samples: int,
    seed: int,
) -> tuple[list[dict[str, str]], list[dict[str, str]], list[dict[str, str]]]:
    """載入並切分 train / val / test（Hugging Face 來源依時間順序 70/15/15 切分）。"""
    if source == "synthetic_smoke":
        rng = random.Random(seed)
        rows = list(SYNTHETIC_SAMPLES)
        rng.shuffle(rows)
        train_rows = rows[:6]
        val_rows = rows[6:9]
        test_rows = rows[9:]
        return train_rows, val_rows, test_rows

    from datasets import load_dataset

    ds = load_dataset(dataset_name, split="train")
    cleaned: list[dict[str, str]] = []
    for row in ds:
        label = normalize_hf_label(row.get("label"))
        text = str(row.get("text") or "").strip()
        ts = str(row.get("time") or "")
        if label and text:
            cleaned.append({"text": text, "label": label, "time": ts})

    # 依時間由舊到新排序，避免未來資訊洩漏至訓練集
    cleaned.sort(key=lambda r: r["time"])
    cleaned = cleaned[:max_samples]

    n = len(cleaned)
    train_end = int(n * 0.70)
    val_end = int(n * 0.85)
    return cleaned[:train_end], cleaned[train_end:val_end], cleaned[val_end:]


def detect_device_and_dtype():
    import torch

    if torch.cuda.is_available():
        return "cuda", torch.float16
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps", torch.float32
    return "cpu", torch.float32


def evaluate_model(
    model: Any,
    tokenizer: Any,
    test_rows: list[dict[str, str]],
    device: str,
    max_length: int,
) -> dict[str, Any]:
    """以固定提示詞與低隨機性（greedy decoding）評估模型並計算 Macro F1。"""
    import torch

    model.eval()
    predictions: list[PredictionInput] = []

    with torch.no_grad():
        for row in test_rows:
            prompt = format_prompt(row["text"])
            inputs = tokenizer(
                prompt,
                return_tensors="pt",
                truncation=True,
                max_length=max_length,
            ).to(device)

            t0 = time.perf_counter()
            output_ids = model.generate(
                **inputs,
                max_new_tokens=6,
                do_sample=False,
                pad_token_id=tokenizer.eos_token_id,
            )
            latency_ms = round((time.perf_counter() - t0) * 1000, 2)

            generated_ids = output_ids[0][inputs["input_ids"].shape[1] :]
            raw_output = tokenizer.decode(generated_ids, skip_special_tokens=True)
            predictions.append(
                {
                    "expected_label": row["label"],
                    "raw_output": raw_output,
                    "latency_ms": latency_ms,
                }
            )

    return dict(evaluate_sentiment_predictions(predictions))


def train_lora(
    model: Any,
    tokenizer: Any,
    train_rows: list[dict[str, str]],
    device: str,
    epochs: int,
    max_length: int,
    learning_rate: float,
    grad_accum: int,
    rank: int,
    alpha: int,
    dropout: float,
) -> tuple[Any, float]:
    """以 LoRA 微調 q_proj / v_proj 並回傳微調後模型與訓練秒數。"""
    import torch
    from peft import LoraConfig, TaskType, get_peft_model

    lora_config = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        r=rank,
        lora_alpha=alpha,
        lora_dropout=dropout,
        target_modules=["q_proj", "v_proj"],
    )
    peft_model = get_peft_model(model, lora_config)
    peft_model.print_trainable_parameters()

    optimizer = torch.optim.AdamW(peft_model.parameters(), lr=learning_rate)
    peft_model.train()
    optimizer.zero_grad()

    started = time.perf_counter()
    for epoch in range(1, epochs + 1):
        running_loss = 0.0
        for step, row in enumerate(train_rows, start=1):
            full_text = (
                f"{format_prompt(row['text'])} {row['label']}{tokenizer.eos_token}"
            )
            encoded = tokenizer(
                full_text,
                return_tensors="pt",
                truncation=True,
                max_length=max_length,
            ).to(device)

            outputs = peft_model(
                input_ids=encoded["input_ids"],
                attention_mask=encoded["attention_mask"],
                labels=encoded["input_ids"],
            )
            loss = outputs.loss / grad_accum
            loss.backward()
            running_loss += outputs.loss.item()

            if step % grad_accum == 0 or step == len(train_rows):
                optimizer.step()
                optimizer.zero_grad()

        avg_loss = running_loss / max(len(train_rows), 1)
        print(f"[Epoch {epoch}/{epochs}] avg_loss={avg_loss:.4f}")

    training_seconds = round(time.perf_counter() - started, 2)
    return peft_model, training_seconds


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-model",
        default="Qwen/Qwen2.5-0.5B-Instruct",
        help="Hugging Face 基礎模型名稱",
    )
    parser.add_argument(
        "--mode",
        choices=["baseline", "train_and_eval"],
        default="train_and_eval",
    )
    parser.add_argument(
        "--dataset-source",
        choices=["synthetic_smoke", "huggingface"],
        default="synthetic_smoke",
    )
    parser.add_argument(
        "--dataset-name",
        default="zhihangliu/alphavantage_financial_sentiment_news",
    )
    parser.add_argument("--max-samples", type=int, default=200)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--max-length", type=int, default=256)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--rank", type=int, default=8)
    parser.add_argument("--alpha", type=int, default=16)
    parser.add_argument("--dropout", type=float, default=0.05)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", default="artifacts/qwen_lora_run")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    random.seed(args.seed)
    torch.manual_seed(args.seed)

    device, dtype = detect_device_and_dtype()
    print(f"Device: {device} | dtype: {dtype} | model: {args.base_model}")

    train_rows, val_rows, test_rows = load_splits(
        source=args.dataset_source,
        dataset_name=args.dataset_name,
        max_samples=args.max_samples,
        seed=args.seed,
    )
    print(
        f"Splits -> train: {len(train_rows)}, "
        f"val: {len(val_rows)}, test: {len(test_rows)}"
    )

    tokenizer = AutoTokenizer.from_pretrained(args.base_model)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        torch_dtype=dtype,
    ).to(device)

    print("Running baseline evaluation...")
    baseline_summary = evaluate_model(
        model, tokenizer, test_rows, device, args.max_length
    )
    print(
        f"Baseline -> Macro F1: {baseline_summary['macro_f1']:.4f} | "
        f"Acc: {baseline_summary['accuracy']:.4f} | "
        f"Format errors: {baseline_summary['format_error_count']}"
    )

    lora_summary: dict[str, Any] | None = None
    training_seconds: float | None = None
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.mode == "train_and_eval":
        print("Starting LoRA fine-tuning...")
        peft_model, training_seconds = train_lora(
            model=model,
            tokenizer=tokenizer,
            train_rows=train_rows,
            device=device,
            epochs=args.epochs,
            max_length=args.max_length,
            learning_rate=args.lr,
            grad_accum=args.grad_accum,
            rank=args.rank,
            alpha=args.alpha,
            dropout=args.dropout,
        )
        adapter_dir = out_dir / "lora_adapter"
        peft_model.save_pretrained(adapter_dir)
        tokenizer.save_pretrained(adapter_dir)
        print(f"Saved LoRA adapter to {adapter_dir}")

        print("Running LoRA evaluation on the exact same test split...")
        lora_summary = evaluate_model(
            peft_model, tokenizer, test_rows, device, args.max_length
        )
        print(
            f"LoRA -> Macro F1: {lora_summary['macro_f1']:.4f} | "
            f"Acc: {lora_summary['accuracy']:.4f} | "
            f"Format errors: {lora_summary['format_error_count']}"
        )

    record = {
        "schema_version": 1,
        "experiment_id": f"qwen-lora-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}",
        "status": "completed",
        "created_at_utc": datetime.now(UTC).isoformat(),
        "base_model": args.base_model,
        "dataset": (
            args.dataset_name
            if args.dataset_source == "huggingface"
            else "synthetic_smoke"
        ),
        "prompt_version": PROMPT_VERSION,
        "seed": args.seed,
        "training": {
            "method": "LoRA",
            "rank": args.rank,
            "alpha": args.alpha,
            "dropout": args.dropout,
            "target_modules": ["q_proj", "v_proj"],
            "learning_rate": args.lr,
            "epochs": args.epochs,
            "max_length": args.max_length,
            "batch_size": 1,
            "gradient_accumulation": args.grad_accum,
            "training_seconds": training_seconds,
        },
        "environment": {
            "device": device,
            "platform": platform.platform(),
            "python_version": platform.python_version(),
        },
        "baseline_metrics": {
            "macro_f1": baseline_summary["macro_f1"],
            "accuracy": baseline_summary["accuracy"],
            "f1_by_label": baseline_summary["f1_by_label"],
            "format_error_count": baseline_summary["format_error_count"],
            "average_latency_ms": baseline_summary["average_latency_ms"],
        },
        "lora_metrics": (
            {
                "macro_f1": lora_summary["macro_f1"],
                "accuracy": lora_summary["accuracy"],
                "f1_by_label": lora_summary["f1_by_label"],
                "format_error_count": lora_summary["format_error_count"],
                "average_latency_ms": lora_summary["average_latency_ms"],
            }
            if lora_summary is not None
            else None
        ),
    }

    report_path = out_dir / "experiment_record.json"
    report_path.write_text(
        json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Saved experiment record to {report_path}")


if __name__ == "__main__":
    main()
