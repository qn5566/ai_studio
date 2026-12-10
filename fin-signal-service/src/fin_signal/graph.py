"""第 13 課：使用 LangGraph 建立金融新聞分析流程（State、Node、Edge）。"""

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
):
    """建立並編譯直線分析 Graph。

    流程：START -> fetch_data -> analyze -> format_output -> END。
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
        return {"final_report": report}

    workflow = StateGraph(AnalysisState)

    # 註冊三個節點（Node）
    workflow.add_node("fetch_data", fetch_data)
    workflow.add_node("analyze", analyze)
    workflow.add_node("format_output", format_output)

    # 連接固定直線邊（Normal Edge）
    workflow.add_edge(START, "fetch_data")
    workflow.add_edge("fetch_data", "analyze")
    workflow.add_edge("analyze", "format_output")
    workflow.add_edge("format_output", END)

    return workflow.compile()
