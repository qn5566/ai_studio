"""離線教學基準：人工向量測試評估流程，不代表真實 Embedding 品質。"""

import argparse
import asyncio
import json
from pathlib import Path

from pydantic import BaseModel, Field

from fin_signal.rag import FinancialChunk, FinancialRAGService, FinancialVectorStore


class Document(BaseModel):
    chunk: FinancialChunk
    embedding: list[float]


class EvaluationCase(BaseModel):
    case_id: str
    query: str
    query_embedding: list[float]
    fiscal_period: str | None = None
    # 空集合表示人工確認目前語料沒有答案。
    relevant_chunk_ids: set[str]


class Dataset(BaseModel):
    documents: list[Document]
    cases: list[EvaluationCase] = Field(min_length=1)


async def evaluate(
    dataset: Dataset, top_k: int, threshold: float, *, filter_period: bool = False
) -> dict:
    if top_k < 1:
        raise ValueError("top_k 必須大於 0")
    if not -1 <= threshold <= 1:
        raise ValueError("threshold 必須介於 -1 與 1")
    store = FinancialVectorStore()
    known_ids = {doc.chunk.chunk_id for doc in dataset.documents}
    if len(known_ids) != len(dataset.documents):
        raise ValueError("chunk_id 不得重複")
    dimensions = {len(doc.embedding) for doc in dataset.documents}
    dimensions.update(len(case.query_embedding) for case in dataset.cases)
    if len(dimensions) != 1 or 0 in dimensions:
        raise ValueError("所有向量須為相同的非零維度")
    for doc in dataset.documents:
        store.add(doc.chunk, doc.embedding)
    service = FinancialRAGService(store, min_similarity_threshold=threshold)
    rows = []
    for case in dataset.cases:
        if not case.relevant_chunk_ids <= known_ids:
            raise ValueError(f"{case.case_id} 的標準證據不存在")
        if filter_period and case.fiscal_period is None:
            raise ValueError("啟用期間篩選時，每題都須明確指定 fiscal_period")
        period = case.fiscal_period if filter_period else None
        retrieved = store.similarity_search(
            case.query_embedding, top_k=top_k, fiscal_period=period
        )
        ids = {chunk.chunk_id for chunk, _ in retrieved}
        hits = len(ids & case.relevant_chunk_ids)
        response = await service.answer_query(
            case.query, case.query_embedding, top_k=top_k, fiscal_period=period
        )
        answerable = bool(case.relevant_chunk_ids)
        rows.append(
            {
                "case_id": case.case_id,
                "query": case.query,
                "fiscal_period_filter": period,
                "relevant_chunk_ids": sorted(case.relevant_chunk_ids),
                "retrieved": [
                    {"chunk_id": chunk.chunk_id, "score": round(score, 4)}
                    for chunk, score in retrieved
                ],
                # Precision@K 固定除以 K；若候選不足 K，缺額視為未命中。
                "precision_at_k": hits / top_k,
                "recall_at_k": hits / len(case.relevant_chunk_ids)
                if answerable
                else None,
                "refused": not response.is_sufficient,
                "answer": response.answer,
                "correct_refusal": not response.is_sufficient
                if not answerable
                else None,
                "false_refusal": not response.is_sufficient if answerable else None,
            }
        )
    answerable_rows = [row for row in rows if row["recall_at_k"] is not None]
    unanswerable_rows = [row for row in rows if row["recall_at_k"] is None]

    def mean(values: list) -> float | None:
        return sum(values) / len(values) if values else None

    return {
        "filter_period": filter_period,
        "top_k": top_k,
        "threshold": threshold,
        "answerable_count": len(answerable_rows),
        "unanswerable_count": len(unanswerable_rows),
        "mean_recall_at_k": mean([r["recall_at_k"] for r in answerable_rows]),
        "mean_precision_at_k": mean([r["precision_at_k"] for r in answerable_rows]),
        "correct_refusal_rate": mean([r["correct_refusal"] for r in unanswerable_rows]),
        "false_refusal_rate": mean([r["false_refusal"] for r in answerable_rows]),
        "cases": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--top-k", type=int, default=1)
    parser.add_argument("--threshold", type=float, default=0.6)
    parser.add_argument("--filter-period", action="store_true")
    args = parser.parse_args()
    dataset = Dataset.model_validate_json(args.cases.read_text(encoding="utf-8"))
    result = asyncio.run(
        evaluate(dataset, args.top_k, args.threshold, filter_period=args.filter_period)
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
