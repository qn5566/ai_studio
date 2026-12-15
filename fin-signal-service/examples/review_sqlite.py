"""第 15 課：使用 SQLite 跨程序保存與恢復人工審核。"""

import argparse
import asyncio

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command

from fin_signal.graph import build_analysis_graph


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "approve", "reject"])
    parser.add_argument("--db", required=True, help="SQLite 資料庫路徑")
    parser.add_argument("--thread-id", required=True, help="案件識別碼")
    parser.add_argument("--ticker", default="NVDA")
    args = parser.parse_args()
    config = {"configurable": {"thread_id": args.thread_id}}

    async with AsyncSqliteSaver.from_conn_string(args.db) as checkpointer:
        graph = build_analysis_graph(require_review=True, checkpointer=checkpointer)
        snapshot = await graph.aget_state(config)
        if args.action == "start":
            if snapshot.values:
                parser.error("此 thread-id 已有案件，請使用新的識別碼")
            await graph.ainvoke({"ticker": args.ticker}, config=config)
            print("已保存案件，等待人工審核")
        else:
            if not snapshot.tasks or not any(
                task.interrupts for task in snapshot.tasks
            ):
                parser.error("此 thread-id 沒有等待審核的案件")
            result = await graph.ainvoke(
                Command(resume=args.action == "approve"), config=config
            )
            print(result.get("final_report", "已駁回，案件結束"))


if __name__ == "__main__":
    asyncio.run(main())
