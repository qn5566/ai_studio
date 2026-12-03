from pathlib import Path

import pytest

from fin_signal.rag_evaluation import Dataset, evaluate


@pytest.fixture
def dataset():
    path = Path(__file__).resolve().parents[1] / "examples" / "rag_cases.json"
    return Dataset.model_validate_json(path.read_text(encoding="utf-8"))


@pytest.mark.asyncio
async def test_threshold_changes_refusal_without_changing_recall(dataset):
    low = await evaluate(dataset, top_k=1, threshold=0.6)
    high = await evaluate(dataset, top_k=1, threshold=0.8)
    assert low["mean_recall_at_k"] == high["mean_recall_at_k"] == 1.0
    assert low["false_refusal_rate"] == 0.0
    assert high["false_refusal_rate"] == 0.5
    # 高相似度的無答案題仍被接受：基準必須揭露這個現有限制。
    assert low["correct_refusal_rate"] == high["correct_refusal_rate"] == 0.0
    assert low["cases"][2]["recall_at_k"] is None


@pytest.mark.asyncio
async def test_precision_uses_k_and_absent_category_is_not_zero(dataset):
    dataset.cases = dataset.cases[:1]
    report = await evaluate(dataset, top_k=5, threshold=0.6)
    assert report["mean_precision_at_k"] == 0.2
    assert report["mean_recall_at_k"] == 1.0
    assert report["correct_refusal_rate"] is None


@pytest.mark.asyncio
async def test_rejects_missing_gold_evidence_and_invalid_k(dataset):
    with pytest.raises(ValueError, match="top_k"):
        await evaluate(dataset, top_k=0, threshold=0.6)
    dataset.cases[0].relevant_chunk_ids = {"missing"}
    with pytest.raises(ValueError, match="標準證據不存在"):
        await evaluate(dataset, top_k=1, threshold=0.6)


@pytest.mark.asyncio
async def test_period_filter_improves_wrong_year_without_hiding_eps_failure(dataset):
    before = await evaluate(dataset, 1, 0.6)
    after = await evaluate(dataset, 1, 0.6, filter_period=True)
    assert before["correct_refusal_rate"] == 0.0
    assert after["correct_refusal_rate"] == 0.5
    assert before["mean_recall_at_k"] == after["mean_recall_at_k"] == 1.0
    assert before["false_refusal_rate"] == after["false_refusal_rate"] == 0.0
    rows = {row["case_id"]: row for row in after["cases"]}
    assert rows["wrong_year"]["refused"] is True
    assert rows["wrong_year"]["retrieved"] == []
    assert rows["missing_eps"]["refused"] is False
    assert [r["chunk_id"] for r in rows["margin"]["retrieved"]] == ["A"]


@pytest.mark.asyncio
async def test_period_filter_runs_before_top_k_and_requires_explicit_period(dataset):
    # C 排名最高但期間錯誤；篩選後仍應有 A，而不是先取 C 再刪除。
    dataset.cases = dataset.cases[:1]
    dataset.cases[0].query_embedding = [0.75, 0, 1]
    result = await evaluate(dataset, 1, 0.6, filter_period=True)
    assert result["cases"][0]["retrieved"][0]["chunk_id"] == "A"
    dataset.cases[0].fiscal_period = None
    with pytest.raises(ValueError, match="明確指定"):
        await evaluate(dataset, 1, 0.6, filter_period=True)
