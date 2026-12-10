"""第 13 課測試：驗證 StateGraph 的狀態傳遞與直線流程。"""

import pytest

from fin_signal.graph import build_analysis_graph
from fin_signal.schemas import EventCategory, SentimentType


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
