"""第 13～14 課測試：StateGraph 狀態傳遞、條件路由與工具呼叫。"""

import pytest

from fin_signal.graph import build_analysis_graph
from fin_signal.schemas import EventCategory, SentimentType, SignalAnalysisResponse


@pytest.mark.asyncio
async def test_analysis_graph_bullish_flow():
    """測試完整直線流程：輸入 -> 取得資料 -> 分析 -> 輸出，並確認原始欄位保留。"""
    graph = build_analysis_graph()

    final_state = await graph.ainvoke({"ticker": "NVDA"})

    # 1. 原本的輸入欄位 ticker 必須被保留
    assert final_state["ticker"] == "NVDA"

    # 2. fetch_data 填入的新聞內容
    assert "beats" in final_state["news_text"]

    # 3. analyze 填入的結構化分析結果
    result = final_state["analysis_result"]
    assert result is not None
    assert result.sentiment == SentimentType.BULLISH
    assert result.event_category == EventCategory.EARNINGS
    assert result.signal_score > 0

    # 4. format_output 填入的最終報告
    assert "[NVDA]" in final_state["final_report"]
    assert "BULLISH" in final_state["final_report"]


@pytest.mark.asyncio
async def test_analysis_graph_with_custom_fetcher():
    """測試注入自訂 news_fetcher 時，看跌新聞能正確跑完流程。"""

    def custom_fetcher(ticker: str) -> str:
        return f"{ticker} faces investigation after profit plunge and revenue misses."

    graph = build_analysis_graph(news_fetcher=custom_fetcher)
    final_state = await graph.ainvoke({"ticker": "ACME"})

    assert final_state["ticker"] == "ACME"
    assert final_state["analysis_result"] is not None
    assert final_state["analysis_result"].sentiment == SentimentType.BEARISH
    assert final_state["analysis_result"].signal_score < 0
    assert "[ACME]" in final_state["final_report"]
    assert "BEARISH" in final_state["final_report"]

@pytest.mark.asyncio
async def test_graph_degrades_when_analyze_missing_result():
    """分析節點未回傳 analysis_result 時，format_output 應安全降級而非拋 KeyError。"""

    async def broken_analyze(state):
        # 模擬 buggy 節點：做事但忘了把 analysis_result 放進回傳 dict
        return {}

    graph = build_analysis_graph(analyze_node=broken_analyze)
    final_state = await graph.ainvoke({"ticker": "NVDA"})

    assert "[NVDA]" in final_state["final_report"]
    assert "無法產生分析報告" in final_state["final_report"]


@pytest.mark.asyncio
async def test_graph_skips_analyze_when_news_empty():
    """news_text 為空時跳過 analyze，直接 format_output，避免 content 驗證失敗。"""

    def empty_fetcher(ticker):
        return ""

    graph = build_analysis_graph(news_fetcher=empty_fetcher)
    final_state = await graph.ainvoke({"ticker": "NVDA"})

    # analyze 被跳過 → analysis_result 不存在或為 None
    assert final_state.get("analysis_result") is None
    assert "[NVDA]" in final_state["final_report"]
    assert "無法產生分析報告" in final_state["final_report"]


@pytest.mark.asyncio
async def test_graph_tool_fails_after_retries():
    """低信心分析 + 工具持續失敗 + 重試耗盡 → 走工具失敗路徑。"""

    async def low_conf_analyze(state):
        return {"analysis_result": SignalAnalysisResponse(
            request_id="t1",
            ticker=state["ticker"],
            sentiment=SentimentType.NEUTRAL,
            event_category=EventCategory.GENERAL,
            signal_score=0.0,
            confidence=0.4,
            rationale="low confidence",
            latency_ms=1.0,
        )}

    def always_fail_tool(ticker):
        raise RuntimeError("tool down")

    graph = build_analysis_graph(
        analyze_node=low_conf_analyze,
        tool_fn=always_fail_tool,
        max_attempts=2,
    )
    final_state = await graph.ainvoke(
        {"ticker": "NVDA"}, config={"recursion_limit": 10}
    )

    assert final_state["tool_attempts"] == 2
    assert final_state["tool_failed"] is True
    assert final_state.get("tool_result") is None
    assert "補強失敗" in final_state["final_report"]


@pytest.mark.asyncio
async def test_graph_tool_succeeds_low_confidence():
    """低信心分析 + 工具成功 → 補強結果寫入報告，不循環。"""

    async def low_conf_analyze(state):
        return {"analysis_result": SignalAnalysisResponse(
            request_id="t2",
            ticker=state["ticker"],
            sentiment=SentimentType.NEUTRAL,
            event_category=EventCategory.GENERAL,
            signal_score=0.0,
            confidence=0.4,
            rationale="low confidence",
            latency_ms=1.0,
        )}

    def rating_tool(ticker):
        return "分析師評等 BUY"

    graph = build_analysis_graph(analyze_node=low_conf_analyze, tool_fn=rating_tool)
    final_state = await graph.ainvoke(
        {"ticker": "NVDA"}, config={"recursion_limit": 10}
    )

    assert final_state.get("tool_result") == "分析師評等 BUY"
    assert final_state["tool_failed"] is False
    assert "補強：分析師評等 BUY" in final_state["final_report"]


@pytest.mark.asyncio
async def test_graph_records_every_tool_attempt():
    """第一次失敗、第二次成功時，兩次工具嘗試都保留追蹤紀錄。"""

    async def low_conf_analyze(state):
        return {"analysis_result": SignalAnalysisResponse(
            request_id="trace-1",
            ticker=state["ticker"],
            sentiment=SentimentType.NEUTRAL,
            event_category=EventCategory.GENERAL,
            signal_score=0.0,
            confidence=0.4,
            rationale="low confidence",
            latency_ms=1.0,
        )}

    calls = 0

    def flaky_tool(ticker):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise TimeoutError(f"{ticker} tool timeout")
        return "分析師評等 BUY"

    graph = build_analysis_graph(
        analyze_node=low_conf_analyze,
        tool_fn=flaky_tool,
        max_attempts=2,
    )
    final_state = await graph.ainvoke(
        {"ticker": "NVDA"}, config={"recursion_limit": 10}
    )

    assert final_state["tool_attempts"] == 2
    assert final_state["tool_result"] == "分析師評等 BUY"
    assert final_state["tool_failed"] is False
    assert len(final_state["tool_attempts_log"]) == 2
    first, second = final_state["tool_attempts_log"]
    assert first["attempt"] == 1
    assert first["status"] == "failed"
    assert first["error"] == "NVDA tool timeout"
    assert first["duration_ms"] >= 0
    assert second["attempt"] == 2
    assert second["status"] == "success"
    assert second["error"] is None
    assert second["duration_ms"] >= 0


@pytest.mark.asyncio
async def test_graph_records_general_node_traces():
    """一般成功流程依執行順序保留三個節點的耗時與狀態。"""
    times = iter([0.0, 0.01, 0.01, 0.06, 0.06, 0.062])
    graph = build_analysis_graph(perf_counter_fn=lambda: next(times))

    final_state = await graph.ainvoke({"ticker": "NVDA"})

    traces = final_state["node_traces"]
    assert [trace["node"] for trace in traces] == [
        "fetch_data",
        "analyze",
        "format_output",
    ]
    assert [trace["duration_ms"] for trace in traces] == pytest.approx(
        [10, 50, 2]
    )
    assert all(trace["status"] == "success" for trace in traces)
    assert all(trace["error"] is None for trace in traces)


@pytest.mark.asyncio
async def test_graph_records_analyze_error_and_degrades():
    """分析例外會留下失敗紀錄，並以 None 進入既有降級報告。"""

    async def failing_analyze(state):
        raise RuntimeError(f"{state['ticker']} analysis unavailable")

    graph = build_analysis_graph(analyze_node=failing_analyze)
    final_state = await graph.ainvoke({"ticker": "NVDA"})

    analyze_trace = final_state["node_traces"][1]
    assert analyze_trace["node"] == "analyze"
    assert analyze_trace["status"] == "failed"
    assert analyze_trace["error"] == "NVDA analysis unavailable"
    assert analyze_trace["duration_ms"] >= 0
    assert final_state["analysis_result"] is None
    assert "無法產生分析報告" in final_state["final_report"]


@pytest.mark.asyncio
async def test_recursion_limit_stops_runaway_loop():
    """節點重試邏輯失效導致無限循環時，recursion_limit 為 graph 層級安全網。"""
    from langgraph.errors import GraphRecursionError

    async def low_conf_analyze(state):
        return {"analysis_result": SignalAnalysisResponse(
            request_id="t3",
            ticker=state["ticker"],
            sentiment=SentimentType.NEUTRAL,
            event_category=EventCategory.GENERAL,
            signal_score=0.0,
            confidence=0.4,
            rationale="low",
            latency_ms=1.0,
        )}

    def always_fail_tool(ticker):
        raise RuntimeError("tool down")

    # max_attempts 設極大，模擬「節點邏輯永不停止重試」的失效情況
    graph = build_analysis_graph(
        analyze_node=low_conf_analyze,
        tool_fn=always_fail_tool,
        max_attempts=1_000_000,
    )
    with pytest.raises(GraphRecursionError):
        await graph.ainvoke({"ticker": "NVDA"}, config={"recursion_limit": 6})


@pytest.mark.asyncio
async def test_graph_waits_for_human_review():
    """分析完成後等待審核，尚未產生最終報告。"""
    from langgraph.checkpoint.memory import InMemorySaver

    graph = build_analysis_graph(
        require_review=True, checkpointer=InMemorySaver()
    )
    config = {"configurable": {"thread_id": "waiting-review"}}

    await graph.ainvoke({"ticker": "NVDA"}, config=config)
    snapshot = await graph.aget_state(config)

    assert snapshot.values["analysis_result"] is not None
    assert "final_report" not in snapshot.values
    assert snapshot.next == ("human_review",)
    assert snapshot.tasks[0].interrupts[0].value["ticker"] == "NVDA"


@pytest.mark.asyncio
@pytest.mark.parametrize("approved", [True, False])
async def test_graph_resumes_after_human_decision(approved):
    """同一 thread 恢復後，依人工核准或駁回決定是否產生報告。"""
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.types import Command

    fetched = []

    def fetch_news(ticker):
        fetched.append(ticker)
        return "NVIDIA earnings beats expectations with record revenue growth."

    graph = build_analysis_graph(
        news_fetcher=fetch_news,
        require_review=True,
        checkpointer=InMemorySaver(),
    )
    config = {"configurable": {"thread_id": f"decision-{approved}"}}
    await graph.ainvoke({"ticker": "NVDA"}, config=config)

    final_state = await graph.ainvoke(Command(resume=approved), config=config)

    assert final_state["approved"] is approved
    assert final_state["analysis_result"] is not None
    assert fetched == ["NVDA"]
    if approved:
        assert "[NVDA]" in final_state["final_report"]
    else:
        assert "final_report" not in final_state
    snapshot = await graph.aget_state(config)
    assert snapshot.next == ()


def test_graph_review_requires_checkpointer():
    """人工審核必須有狀態保存才能恢復。"""
    with pytest.raises(ValueError, match="checkpointer"):
        build_analysis_graph(require_review=True)


@pytest.mark.asyncio
async def test_graph_records_human_review_waiting_time():
    """送審時間先保存進 State，恢復時依原時間計算人工等待時間。"""
    from datetime import UTC, datetime

    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.types import Command

    times = iter([
        datetime(2026, 12, 15, 1, 0, 0, tzinfo=UTC),
        datetime(2026, 12, 15, 1, 0, 3, 500000, tzinfo=UTC),
    ])
    graph = build_analysis_graph(
        require_review=True,
        checkpointer=InMemorySaver(),
        now_fn=lambda: next(times),
    )
    config = {"configurable": {"thread_id": "timed-review"}}

    await graph.ainvoke({"ticker": "NVDA"}, config=config)
    waiting_state = await graph.aget_state(config)
    requested_at = "2026-12-15T01:00:00+00:00"
    assert waiting_state.values["review_requested_at"] == requested_at
    assert "review_waiting_ms" not in waiting_state.values
    assert waiting_state.next == ("human_review",)

    final_state = await graph.ainvoke(Command(resume=True), config=config)

    assert final_state["review_requested_at"] == requested_at
    assert final_state["review_waiting_ms"] == 3500


@pytest.mark.asyncio
@pytest.mark.parametrize("approved", [True, False])
async def test_sqlite_review_survives_process_restart(tmp_path, approved):
    """獨立程序送審結束後，新連線與 Graph 仍能恢復原案。"""
    import asyncio
    import os
    import sys
    from pathlib import Path

    from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
    from langgraph.types import Command

    project_root = Path(__file__).resolve().parents[1]
    database = str(tmp_path / "reviews.sqlite")
    config = {"configurable": {"thread_id": "persistent-review"}}
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        str(project_root / "examples" / "review_sqlite.py"),
        "start",
        "--db", database,
        "--thread-id", "persistent-review",
        env={**os.environ, "PYTHONPATH": str(project_root / "src")},
    )
    assert await process.wait() == 0

    def unexpected_fetch(ticker):
        pytest.fail("恢復時不應重抓新聞")

    async with AsyncSqliteSaver.from_conn_string(database) as checkpointer:
        graph = build_analysis_graph(
            news_fetcher=unexpected_fetch,
            require_review=True,
            checkpointer=checkpointer,
        )
        snapshot = await graph.aget_state(config)
        assert snapshot.next == ("human_review",)
        assert snapshot.values["news_text"]
        original_result = snapshot.values["analysis_result"]
        assert original_result.ticker == "NVDA"
        assert "final_report" not in snapshot.values
        other = await graph.aget_state(
            {"configurable": {"thread_id": "other-review"}}
        )
        assert not other.values

        result = await graph.ainvoke(Command(resume=approved), config=config)
        assert result["approved"] is approved
        assert result["analysis_result"] == original_result
        assert ("final_report" in result) is approved
        assert (await graph.aget_state(config)).next == ()
