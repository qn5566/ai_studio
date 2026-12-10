"""第 13～14 課：LangGraph 金融新聞分析（State、Node、條件路由、工具）。"""

from collections.abc import Awaitable, Callable
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from fin_signal.schemas import NewsAnalysisRequest, SignalAnalysisResponse
from fin_signal.service import SignalAnalysisService

DEFAULT_SAMPLE_NEWS: dict[str, str] = {
    "NVDA": (
        "NVIDIA quarterly earnings beats expectations with record revenue growth "
        "and strong data center demand."
    ),
    "TSLA": (
        "Tesla quarterly revenue misses estimates amid price drop and margin decline."
    ),
}


class AnalysisState(TypedDict, total=False):
    """整條分析流程共用的狀態（State）。

    每個 Node 只需回傳自己新增或修改的欄位，LangGraph 會自動合併進 State。
    """

    ticker: str
    news_text: str
    analysis_result: SignalAnalysisResponse | None
    final_report: str
    tool_attempts: int
    tool_result: str | None
    tool_failed: bool


def default_news_fetcher(ticker: str) -> str:
    """預設的模擬新聞取得函式（本課不抓取外部網站）。"""
    normalized = ticker.upper()
    return DEFAULT_SAMPLE_NEWS.get(
        normalized,
        (
            f"{normalized} announced routine corporate updates "
            "with no major earnings change."
        ),
    )


def build_analysis_graph(
    news_fetcher: Callable[[str], str] | None = None,
    service: SignalAnalysisService | None = None,
    analyze_node: Callable[[AnalysisState], Awaitable[dict[str, Any]]] | None = None,
    tool_fn: Callable[[str], str] | None = None,
    max_attempts: int = 2,
    confidence_threshold: float = 0.7,
):
    """建立並編譯分析 Graph（含條件路由與可選工具補強）。

    流程：fetch_data -> analyze -> call_tool(循環) -> format_output。
    tool_fn 為 None 時不啟用工具路徑，行為等同第 13 課直線圖。
    """
    fetcher = news_fetcher or default_news_fetcher
    analysis_service = service or SignalAnalysisService(use_llm=False)

    def fetch_data(state: AnalysisState) -> dict[str, str]:
        """節點 1：依股票代號取得新聞內容。"""
        ticker = state["ticker"]
        news_text = fetcher(ticker)
        return {"news_text": news_text}

    async def default_analyze(
        state: AnalysisState,
    ) -> dict[str, SignalAnalysisResponse]:
        """節點 2：呼叫 SignalAnalysisService 分析新聞。"""
        request = NewsAnalysisRequest(
            headline=f"{state['ticker']} News Update",
            content=state["news_text"],
            ticker=state["ticker"],
        )
        result = await analysis_service.analyze(request)
        return {"analysis_result": result}
    analyze = analyze_node or default_analyze

    def format_output(state: AnalysisState) -> dict[str, str]:
        """節點 3：將分析結果整理成可讀摘要。"""
        result = state.get("analysis_result")
        if result is None:
            return {"final_report": f"[{state['ticker']}] 無法產生分析報告"}

        report = (
            f"[{state['ticker']}] "
            f"情緒：{result.sentiment.value} | "
            f"事件：{result.event_category.value} | "
            f"分數：{result.signal_score:.2f}"
        )
        if state.get("tool_result"):
            report += f" | 補強：{state['tool_result']}"
        elif state.get("tool_failed"):
            report += " | 補強失敗"
        return {"final_report": report}

    def route_after_fetch(state: AnalysisState) -> str:
        """條件路由：news_text 有內容去 analyze，為空直接去 format_output。"""
        if state.get("news_text"):
            return "analyze"
        return "format_output"

    def route_after_analyze(state: AnalysisState) -> str:
        """條件路由：無分析或信心足夠 → format_output；信心不足且有工具 → call_tool。"""
        result = state.get("analysis_result")
        if result is None or tool_fn is None:
            return "format_output"
        if result.confidence >= confidence_threshold:
            return "format_output"
        return "call_tool"

    def call_tool(state: AnalysisState) -> dict[str, Any]:
        """節點 4：呼叫注入工具補強；失敗時計次，超過 max_attempts 標記失敗。"""
        attempts = state.get("tool_attempts", 0) + 1
        try:
            result = tool_fn(state["ticker"])
        except Exception:
            return {
                "tool_attempts": attempts,
                "tool_result": None,
                "tool_failed": attempts >= max_attempts,
            }
        return {"tool_attempts": attempts, "tool_result": result, "tool_failed": False}

    def route_after_tool(state: AnalysisState) -> str:
        """條件路由：成功或耗盡 → format_output；失敗可重試 → call_tool（循環）。"""
        if state.get("tool_result"):
            return "format_output"
        if state.get("tool_failed"):
            return "format_output"
        return "call_tool"

    workflow = StateGraph(AnalysisState)

    # 註冊節點（Node）
    workflow.add_node("fetch_data", fetch_data)
    workflow.add_node("analyze", analyze)
    workflow.add_node("call_tool", call_tool)
    workflow.add_node("format_output", format_output)

    # 連接邊：fetch_data 與 analyze 之後用條件路由，call_tool 可循環重試
    workflow.add_edge(START, "fetch_data")
    # 有新聞 → analyze；空新聞 → 跳過 analyze 直接 format_output
    workflow.add_conditional_edges("fetch_data", route_after_fetch)
    # 信心足夠 → format_output；信心不足且有工具 → call_tool
    workflow.add_conditional_edges("analyze", route_after_analyze)
    # 工具成功或耗盡 → format_output；失敗可重試 → call_tool（循環）
    workflow.add_conditional_edges("call_tool", route_after_tool)
    workflow.add_edge("format_output", END)

    return workflow.compile()
