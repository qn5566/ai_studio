"""第 16 課測試：Graph 執行追蹤彙整。"""

import pytest

from fin_signal.graph import build_analysis_graph
from fin_signal.graph_evaluation import summarize_graph_run


def test_summarize_graph_run_separates_execution_tool_and_waiting_time():
    state = {
        "node_traces": [
            {
                "node": "fetch_data",
                "duration_ms": 10.0,
                "status": "success",
                "error": None,
            },
            {
                "node": "analyze",
                "duration_ms": 50.0,
                "status": "failed",
                "error": "model unavailable",
            },
            {
                "node": "format_output",
                "duration_ms": 2.0,
                "status": "success",
                "error": None,
            },
        ],
        "tool_attempts_log": [
            {"attempt": 1, "duration_ms": 8.0, "status": "failed"},
            {"attempt": 2, "duration_ms": 3.0, "status": "success"},
        ],
        "review_waiting_ms": 28_800_000.0,
        "analysis_mode": "llm",
        "model_usage": {
            "input_tokens": 1200,
            "output_tokens": 300,
            "model_cost_usd": 0.0042,
        },
    }

    summary = summarize_graph_run(state)

    assert summary == {
        "total_execution_ms": 62.0,
        "slowest_node": "analyze",
        "failed_nodes": ["analyze"],
        "failed_node_count": 1,
        "tool_attempt_count": 2,
        "tool_execution_ms": 11.0,
        "review_waiting_ms": 28_800_000.0,
        "input_tokens": 1200,
        "output_tokens": 300,
        "model_cost_usd": 0.0042,
    }


def test_summarize_graph_run_handles_empty_traces():
    assert summarize_graph_run({}) == {
        "total_execution_ms": 0,
        "slowest_node": None,
        "failed_nodes": [],
        "failed_node_count": 0,
        "tool_attempt_count": 0,
        "tool_execution_ms": 0,
        "review_waiting_ms": None,
        "input_tokens": None,
        "output_tokens": None,
        "model_cost_usd": None,
    }


def test_summarize_graph_run_reports_unknown_llm_usage_as_none():
    summary = summarize_graph_run({"analysis_mode": "llm"})

    assert summary["input_tokens"] is None
    assert summary["output_tokens"] is None
    assert summary["model_cost_usd"] is None


@pytest.mark.asyncio
async def test_rule_graph_summary_reports_zero_model_usage():
    """預設規則 Graph 的實際 State 可直接產生零模型用量摘要。"""
    graph = build_analysis_graph()

    final_state = await graph.ainvoke({"ticker": "NVDA"})
    summary = summarize_graph_run(final_state)

    assert final_state["analysis_mode"] == "rule"
    assert summary["input_tokens"] == 0
    assert summary["output_tokens"] == 0
    assert summary["model_cost_usd"] == 0.0
    assert summary["slowest_node"] in {
        "fetch_data",
        "analyze",
        "format_output",
    }
    assert summary["failed_node_count"] == 0
