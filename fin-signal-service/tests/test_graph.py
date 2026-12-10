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
