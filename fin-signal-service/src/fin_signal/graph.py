"""第 13～16 課：LangGraph 金融新聞分析、人工審核與流程追蹤。"""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from time import perf_counter
from typing import Any, TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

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
    tool_attempts_log: list[dict[str, Any]]
    approved: bool
    review_requested_at: str
    review_waiting_ms: float
    node_traces: list[dict[str, Any]]
    analysis_mode: str
    model_usage: dict[str, int | float | None]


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
    require_review: bool = False,
    checkpointer: BaseCheckpointSaver | None = None,
    now_fn: Callable[[], datetime] | None = None,
    perf_counter_fn: Callable[[], float] | None = None,
):
    """建立並編譯分析 Graph（含條件路由與可選工具補強）。

    流程：fetch_data -> analyze -> call_tool(循環) -> format_output。
    tool_fn 為 None 時不啟用工具路徑。
    require_review 啟用後，在輸出前以 interrupt 等待布林審核決定。
    呼叫端需提供 checkpointer 與每件案件獨立的 thread_id，
    再以同一 thread_id 傳入 Command(resume=True/False) 恢復。
    """
    if require_review and checkpointer is None:
        raise ValueError("人工審核需要 checkpointer 保存與恢復狀態")
    output_destination = "prepare_review" if require_review else "format_output"
    fetcher = news_fetcher or default_news_fetcher
    analysis_service = service or SignalAnalysisService(use_llm=False)
    current_time = now_fn or (lambda: datetime.now(UTC))
    monotonic_time = perf_counter_fn or perf_counter

    def append_trace(
        state: AnalysisState,
        node: str,
        started_at: float,
        status: str = "success",
        error: str | None = None,
    ) -> list[dict[str, Any]]:
        trace = {
            "node": node,
            "duration_ms": (monotonic_time() - started_at) * 1000,
            "status": status,
            "error": error,
        }
        return [*state.get("node_traces", []), trace]

    def fetch_data(state: AnalysisState) -> dict[str, Any]:
        """節點 1：依股票代號取得新聞內容。"""
        started_at = monotonic_time()
        ticker = state["ticker"]
        try:
            news_text = fetcher(ticker)
            traces = append_trace(state, "fetch_data", started_at)
        except Exception as exc:
            news_text = ""
            traces = append_trace(
                state, "fetch_data", started_at, "failed", str(exc)
            )
        return {"news_text": news_text, "node_traces": traces}

    async def default_analyze(
        state: AnalysisState,
    ) -> dict[str, Any]:
        """節點 2：呼叫 SignalAnalysisService 分析新聞。"""
        request = NewsAnalysisRequest(
            headline=f"{state['ticker']} News Update",
            content=state["news_text"],
            ticker=state["ticker"],
        )
        result = await analysis_service.analyze(request)
        mode = "llm" if analysis_service.use_llm else "rule"
        return {"analysis_result": result, "analysis_mode": mode}
    analyze_impl = analyze_node or default_analyze

    async def analyze(state: AnalysisState) -> dict[str, Any]:
        """執行可注入的分析節點，並保存成功或降級失敗的追蹤資料。"""
        started_at = monotonic_time()
        try:
            update = await analyze_impl(state)
            traces = append_trace(state, "analyze", started_at)
        except Exception as exc:
            update = {"analysis_result": None}
            traces = append_trace(state, "analyze", started_at, "failed", str(exc))
        return {**update, "node_traces": traces}

    def format_output(state: AnalysisState) -> dict[str, Any]:
        """節點 3：將分析結果整理成可讀摘要。"""
        started_at = monotonic_time()
        result = state.get("analysis_result")
        if result is None:
            report = f"[{state['ticker']}] 無法產生分析報告"
            return {
                "final_report": report,
                "node_traces": append_trace(state, "format_output", started_at),
            }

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
        return {
            "final_report": report,
            "node_traces": append_trace(state, "format_output", started_at),
        }

    def route_after_fetch(state: AnalysisState) -> str:
        """條件路由：news_text 有內容去 analyze，為空直接去 format_output。"""
        if state.get("news_text"):
            return "analyze"
        return output_destination

    def route_after_analyze(state: AnalysisState) -> str:
        """條件路由：無分析或信心足夠 → format_output；信心不足且有工具 → call_tool。"""
        result = state.get("analysis_result")
        if result is None or tool_fn is None:
            return output_destination
        if result.confidence >= confidence_threshold:
            return output_destination
        return "call_tool"

    def call_tool(state: AnalysisState) -> dict[str, Any]:
        """節點 4：呼叫工具，逐次記錄結果與耗時，並限制失敗重試次數。"""
        attempts = state.get("tool_attempts", 0) + 1
        started_at = monotonic_time()
        try:
            result = tool_fn(state["ticker"])
            status = "success"
            error = None
        except Exception as exc:
            result = None
            status = "failed"
            error = str(exc)

        log = {
            "attempt": attempts,
            "duration_ms": (monotonic_time() - started_at) * 1000,
            "status": status,
            "error": error,
        }
        return {
            "tool_attempts": attempts,
            "tool_result": result,
            "tool_failed": status == "failed" and attempts >= max_attempts,
            "tool_attempts_log": [*state.get("tool_attempts_log", []), log],
        }

    def route_after_tool(state: AnalysisState) -> str:
        """條件路由：成功或耗盡 → format_output；失敗可重試 → call_tool（循環）。"""
        if state.get("tool_result"):
            return output_destination
        if state.get("tool_failed"):
            return output_destination
        return "call_tool"

    def prepare_review(state: AnalysisState) -> dict[str, str]:
        """在暫停前保存第一次送審時間，供跨程序恢復後計算等待時間。"""
        if state.get("review_requested_at"):
            return {}
        return {"review_requested_at": current_time().isoformat()}

    def human_review(state: AnalysisState) -> dict[str, bool | float]:
        """暫停供人工核對，恢復時取得布林審核決定。"""
        result = state.get("analysis_result")
        decision = interrupt({
            "ticker": state["ticker"],
            "news_text": state.get("news_text", ""),
            "analysis_result": result.model_dump(mode="json") if result else None,
            "tool_result": state.get("tool_result"),
            "tool_failed": state.get("tool_failed", False),
        })
        if not isinstance(decision, bool):
            raise ValueError("審核決定必須是 bool")
        requested_at = datetime.fromisoformat(state["review_requested_at"])
        waiting_ms = (current_time() - requested_at).total_seconds() * 1000
        return {"approved": decision, "review_waiting_ms": waiting_ms}

    def route_after_review(state: AnalysisState) -> str:
        if state["approved"]:
            return "format_output"
        return END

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
    if require_review:
        workflow.add_node("prepare_review", prepare_review)
        workflow.add_node("human_review", human_review)
        workflow.add_edge("prepare_review", "human_review")
        workflow.add_conditional_edges("human_review", route_after_review)
    workflow.add_edge("format_output", END)

    return workflow.compile(checkpointer=checkpointer)
