"""PostgreSQL 人工審核案件儲存層（支援 Transaction 與 FOR UPDATE 防併發）。"""

import json
import os
from collections.abc import Mapping
from contextlib import AbstractAsyncContextManager
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, Field


class ReviewStatus(StrEnum):
    """人工審核案件狀態。"""

    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class ReviewDecision(StrEnum):
    """審核者可執行的決定動作。"""

    APPROVE = "APPROVE"
    REJECT = "REJECT"


class DuplicateReviewCaseError(ValueError):
    """嘗試以已存在的 thread_id 重複開案。"""


class ReviewCaseNotFoundError(LookupError):
    """查無對應的審核案件。"""


class ReviewAlreadyDecidedError(RuntimeError):
    """案件已由其他審核者處理完成，禁止重複核准或覆蓋。"""


class ReviewCase(BaseModel):
    """人工審核案件資料模型。"""

    model_config = ConfigDict(str_strip_whitespace=True)

    thread_id: str = Field(..., min_length=1)
    ticker: str = Field(..., min_length=1, max_length=16)
    status: ReviewStatus
    analysis_payload: dict[str, Any]
    target_price: Decimal | None = Field(default=None, ge=Decimal("0"))
    reviewed_by: str | None = None
    review_note: str | None = None
    created_at: datetime
    reviewed_at: datetime | None = None


class AsyncPostgresConnection(Protocol):
    """相容 asyncpg 風格的非同步 PostgreSQL 單一連線協定。"""

    def transaction(self) -> AbstractAsyncContextManager[Any]: ...

    async def fetchrow(
        self, query: str, *args: Any
    ) -> Mapping[str, Any] | None: ...

    async def execute(self, query: str, *args: Any) -> str: ...


class AsyncPostgresPool(Protocol):
    """相容 asyncpg.Pool 的非同步連線池協定。"""

    def acquire(
        self,
    ) -> AbstractAsyncContextManager[AsyncPostgresConnection]: ...


def get_database_url(env_var: str = "DATABASE_URL") -> str:
    """從環境變數讀取 PostgreSQL 連線字串，避免帳密寫進原始碼。"""
    url = os.getenv(env_var, "").strip()
    if not url:
        raise ValueError(f"缺少必要的環境變數 {env_var}")
    if not url.startswith(("postgresql://", "postgres://")):
        raise ValueError(
            f"{env_var} 必須使用 postgresql:// 或 postgres:// 開頭"
        )
    return url


def _row_to_review_case(row: Mapping[str, Any]) -> ReviewCase:
    raw_payload = row["analysis_payload"]
    payload = (
        json.loads(raw_payload)
        if isinstance(raw_payload, str)
        else dict(raw_payload)
    )
    raw_price = row["target_price"]
    price = (
        Decimal(str(raw_price))
        if raw_price is not None and not isinstance(raw_price, Decimal)
        else raw_price
    )
    return ReviewCase(
        thread_id=str(row["thread_id"]),
        ticker=str(row["ticker"]),
        status=ReviewStatus(str(row["status"])),
        analysis_payload=payload,
        target_price=price,
        reviewed_by=row["reviewed_by"],
        review_note=row["review_note"],
        created_at=row["created_at"],
        reviewed_at=row["reviewed_at"],
    )


class PostgresReviewRepository:
    """使用 Connection Pool 與 Row-Level Locking 管理人工審核案件。"""

    _INSERT_CASE_SQL = """
        INSERT INTO review_cases (
            thread_id, ticker, analysis_payload, target_price
        )
        VALUES ($1, $2, $3::jsonb, $4)
        RETURNING thread_id, ticker, status, analysis_payload, target_price,
                  reviewed_by, review_note, created_at, reviewed_at
    """

    _SELECT_CASE_SQL = """
        SELECT thread_id, ticker, status, analysis_payload, target_price,
               reviewed_by, review_note, created_at, reviewed_at
        FROM review_cases
        WHERE thread_id = $1
    """

    _SELECT_CASE_FOR_UPDATE_SQL = """
        SELECT thread_id, ticker, status, analysis_payload, target_price,
               reviewed_by, review_note, created_at, reviewed_at
        FROM review_cases
        WHERE thread_id = $1
        FOR UPDATE
    """

    _UPDATE_CASE_STATUS_SQL = """
        UPDATE review_cases
        SET status = $1,
            reviewed_by = $2,
            review_note = $3,
            reviewed_at = NOW()
        WHERE thread_id = $4
        RETURNING thread_id, ticker, status, analysis_payload, target_price,
                  reviewed_by, review_note, created_at, reviewed_at
    """

    _INSERT_AUDIT_LOG_SQL = """
        INSERT INTO review_audit_logs (thread_id, action, actor, note)
        VALUES ($1, $2, $3, $4)
    """

    def __init__(self, pool: AsyncPostgresPool) -> None:
        self._pool = pool

    async def create_case(
        self,
        thread_id: str,
        ticker: str,
        analysis_payload: dict[str, Any],
        actor: str,
        target_price: Decimal | None = None,
        note: str | None = None,
    ) -> ReviewCase:
        """建立待審核案件並在同一交易內寫入 CREATED 稽核紀錄。"""
        payload_json = json.dumps(analysis_payload, ensure_ascii=False)
        normalized_ticker = ticker.strip().upper()

        async with self._pool.acquire() as conn, conn.transaction():
            row = await conn.fetchrow(
                self._INSERT_CASE_SQL,
                thread_id,
                normalized_ticker,
                payload_json,
                target_price,
            )
            if row is None:
                raise RuntimeError("建立審核案件失敗：未回傳資料列")
            await conn.execute(
                self._INSERT_AUDIT_LOG_SQL,
                thread_id,
                "CREATED",
                actor,
                note,
            )
            return _row_to_review_case(row)

    async def get_case(self, thread_id: str) -> ReviewCase | None:
        """查詢單筆審核案件。"""
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(self._SELECT_CASE_SQL, thread_id)
            return _row_to_review_case(row) if row is not None else None

    async def decide_case(
        self,
        thread_id: str,
        decision: ReviewDecision,
        reviewer: str,
        note: str | None = None,
    ) -> ReviewCase:
        """以 SELECT ... FOR UPDATE 鎖定案件列，原子執行核准或駁回。"""
        new_status = (
            ReviewStatus.APPROVED
            if decision == ReviewDecision.APPROVE
            else ReviewStatus.REJECTED
        )

        async with self._pool.acquire() as conn, conn.transaction():
            locked_row = await conn.fetchrow(
                self._SELECT_CASE_FOR_UPDATE_SQL, thread_id
            )
            if locked_row is None:
                raise ReviewCaseNotFoundError(f"查無案件: {thread_id}")

            current_status = ReviewStatus(str(locked_row["status"]))
            if current_status != ReviewStatus.PENDING:
                raise ReviewAlreadyDecidedError(
                    f"案件 {thread_id} 已經是 {current_status.value}，不可重複審核"
                )

            updated_row = await conn.fetchrow(
                self._UPDATE_CASE_STATUS_SQL,
                new_status.value,
                reviewer,
                note,
                thread_id,
            )
            if updated_row is None:
                raise RuntimeError(f"更新案件 {thread_id} 狀態失敗")

            await conn.execute(
                self._INSERT_AUDIT_LOG_SQL,
                thread_id,
                new_status.value,
                reviewer,
                note,
            )
            return _row_to_review_case(updated_row)
