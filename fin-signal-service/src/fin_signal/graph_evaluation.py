"""第 16 課：彙整 LangGraph 執行追蹤資料。"""

from typing import Any, TypedDict


class GraphRunSummary(TypedDict):
    """單次 Graph 執行的追蹤摘要。"""

    total_execution_ms: float
    slowest_node: str | None
    failed_nodes: list[str]
    failed_node_count: int
    tool_attempt_count: int
    tool_execution_ms: float
    review_waiting_ms: float | None
    input_tokens: int | None
    output_tokens: int | None
    model_cost_usd: float | None


def summarize_graph_run(state: dict[str, Any]) -> GraphRunSummary:
    """彙整一般節點、工具重試與人工等待時間。

    total_execution_ms 只加總 node_traces。工具與人工等待分開回報，
    避免重複計算或把人工反應時間誤判為系統效能。
    """
    node_traces = state.get("node_traces", [])
    tool_traces = state.get("tool_attempts_log", [])
    slowest = max(
        node_traces,
        key=lambda trace: trace["duration_ms"],
        default=None,
    )
    failed_nodes = [
        trace["node"]
        for trace in node_traces
        if trace["status"] == "failed"
    ]
    usage = state.get("model_usage", {})
    if state.get("analysis_mode") == "rule":
        input_tokens = 0
        output_tokens = 0
        model_cost_usd = 0.0
    else:
        input_tokens = usage.get("input_tokens")
        output_tokens = usage.get("output_tokens")
        model_cost_usd = usage.get("model_cost_usd")

    return {
        "total_execution_ms": sum(
            trace["duration_ms"] for trace in node_traces
        ),
        "slowest_node": slowest["node"] if slowest else None,
        "failed_nodes": failed_nodes,
        "failed_node_count": len(failed_nodes),
        "tool_attempt_count": len(tool_traces),
        "tool_execution_ms": sum(
            trace["duration_ms"] for trace in tool_traces
        ),
        "review_waiting_ms": state.get("review_waiting_ms"),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "model_cost_usd": model_cost_usd,
    }
