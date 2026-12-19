import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from fin_signal.review_store import (
    DuplicateReviewCaseError,
    PostgresReviewRepository,
    ReviewAlreadyDecidedError,
    ReviewCaseNotFoundError,
    ReviewDecision,
    ReviewStatus,
    get_database_url,
)

MIGRATION_PATH = (
    Path(__file__).resolve().parents[1]
    / "migrations"
    / "001_create_review_tables.sql"
)


class FakePostgresConnection:
    """模擬支援 MVCC 隔離、Transaction Commit/Rollback 與 FOR UPDATE 列級鎖的連線。"""

    def __init__(self, db: "FakePostgresDatabase") -> None:
        self._db = db
        self._in_tx = False
        self._pending_cases: dict[str, dict[str, Any]] = {}
        self._pending_logs: list[dict[str, Any]] = []
        self._held_locks: list[asyncio.Lock] = []

    @asynccontextmanager
    async def transaction(self):
        self._in_tx = True
        self._pending_cases = {}
        self._pending_logs = []
        try:
            yield self
            # 模擬 COMMIT：僅在整筆交易成功時才把本交易變更寫入共享資料表
            for thread_id, row in self._pending_cases.items():
                self._db.cases[thread_id] = deepcopy(row)
            for log in self._pending_logs:
                entry = deepcopy(log)
                entry["id"] = len(self._db.audit_logs) + 1
                self._db.audit_logs.append(entry)
        except Exception:
            # 模擬 ROLLBACK：只丟棄本交易的未提交變更，絕不影響其他已提交交易
            self._pending_cases.clear()
            self._pending_logs.clear()
            raise
        finally:
            self._pending_cases.clear()
            self._pending_logs.clear()
            for lock in reversed(self._held_locks):
                lock.release()
            self._held_locks.clear()
            self._in_tx = False

    def _read_case(self, thread_id: str) -> dict[str, Any] | None:
        if thread_id in self._pending_cases:
            return deepcopy(self._pending_cases[thread_id])
        row = self._db.cases.get(thread_id)
        return deepcopy(row) if row is not None else None

    async def fetchrow(self, query: str, *args: Any) -> dict[str, Any] | None:
        sql = " ".join(query.split()).upper()

        if sql.startswith("INSERT INTO REVIEW_CASES"):
            thread_id, ticker, payload_json, target_price = args
            if thread_id in self._db.cases or thread_id in self._pending_cases:
                raise DuplicateReviewCaseError(f"thread_id 已存在: {thread_id}")
            row = {
                "thread_id": thread_id,
                "ticker": ticker,
                "status": ReviewStatus.PENDING.value,
                "analysis_payload": payload_json,
                "target_price": target_price,
                "reviewed_by": None,
                "review_note": None,
                "created_at": datetime.now(UTC),
                "reviewed_at": None,
            }
            if self._in_tx:
                self._pending_cases[thread_id] = row
            else:
                self._db.cases[thread_id] = row
            return deepcopy(row)

        if sql.startswith("SELECT") and "FROM REVIEW_CASES" in sql:
            thread_id = args[0]
            if "FOR UPDATE" in sql:
                assert self._in_tx, "FOR UPDATE 必須在 transaction 內執行"
                lock = self._db.row_locks.setdefault(thread_id, asyncio.Lock())
                await lock.acquire()
                self._held_locks.append(lock)
                # 讓出事件迴圈，確保併發測試中兩個協程確實交錯競爭
                await asyncio.sleep(0)
            return self._read_case(thread_id)

        if sql.startswith("UPDATE REVIEW_CASES"):
            new_status, reviewer, note, thread_id = args
            row = self._read_case(thread_id)
            if row is None:
                return None
            row["status"] = new_status
            row["reviewed_by"] = reviewer
            row["review_note"] = note
            row["reviewed_at"] = datetime.now(UTC)
            if self._in_tx:
                self._pending_cases[thread_id] = row
            else:
                self._db.cases[thread_id] = row
            return deepcopy(row)

        raise AssertionError(f"未預期的 fetchrow SQL: {query}")

    async def execute(self, query: str, *args: Any) -> str:
        sql = " ".join(query.split()).upper()
        if sql.startswith("INSERT INTO REVIEW_AUDIT_LOGS"):
            if self._db.fail_next_audit_insert:
                self._db.fail_next_audit_insert = False
                raise RuntimeError("模擬稽核表寫入失敗")
            thread_id, action, actor, note = args
            log_entry = {
                "thread_id": thread_id,
                "action": action,
                "actor": actor,
                "note": note,
                "created_at": datetime.now(UTC),
            }
            if self._in_tx:
                self._pending_logs.append(log_entry)
            else:
                log_entry["id"] = len(self._db.audit_logs) + 1
                self._db.audit_logs.append(log_entry)
            return "INSERT 0 1"
        raise AssertionError(f"未預期的 execute SQL: {query}")


class FakePostgresDatabase:
    """模擬連線池（Pool）與共享的資料表狀態。"""

    def __init__(self) -> None:
        self.cases: dict[str, dict[str, Any]] = {}
        self.audit_logs: list[dict[str, Any]] = []
        self.row_locks: dict[str, asyncio.Lock] = {}
        self.fail_next_audit_insert = False

    @asynccontextmanager
    async def acquire(self):
        yield FakePostgresConnection(self)


def test_migration_sql_contains_postgres_constraints_and_indexes():
    """驗證 PostgreSQL Migration SQL 包含正式型別、約束、外鍵與部分索引。"""
    sql = MIGRATION_PATH.read_text(encoding="utf-8")
    upper_sql = sql.upper()

    assert "CREATE TABLE IF NOT EXISTS REVIEW_CASES" in upper_sql
    assert "CREATE TABLE IF NOT EXISTS REVIEW_AUDIT_LOGS" in upper_sql
    assert "JSONB" in upper_sql
    assert "NUMERIC(12, 4)" in upper_sql
    assert "TIMESTAMPTZ" in upper_sql
    assert "REFERENCES REVIEW_CASES(THREAD_ID)" in upper_sql
    assert "WHERE STATUS = 'PENDING'" in upper_sql


def test_get_database_url_reads_env_and_validates_scheme(
    monkeypatch: pytest.MonkeyPatch,
):
    """驗證連線字串由環境變數注入，且必須為 PostgreSQL 格式。"""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(ValueError, match="DATABASE_URL"):
        get_database_url()

    monkeypatch.setenv("DATABASE_URL", "sqlite:///local.db")
    with pytest.raises(ValueError, match="postgresql"):
        get_database_url()

    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql://fin_app:secret@localhost:5432/fin_signal",
    )
    assert get_database_url().startswith("postgresql://")


@pytest.mark.asyncio
async def test_create_and_fetch_review_case_with_audit_log():
    """建立待審案件時，應同時寫入主表與 CREATED 稽核紀錄，並禁止重複 thread_id。"""
    db = FakePostgresDatabase()
    repo = PostgresReviewRepository(pool=db)

    created = await repo.create_case(
        thread_id="case-001",
        ticker="nvda",
        analysis_payload={"sentiment": "BULLISH", "signal_score": 0.85},
        target_price=Decimal("150.5000"),
        actor="analysis-graph",
    )

    assert created.thread_id == "case-001"
    assert created.ticker == "NVDA"
    assert created.status == ReviewStatus.PENDING
    assert created.target_price == Decimal("150.5000")
    assert len(db.audit_logs) == 1
    assert db.audit_logs[0]["action"] == "CREATED"

    fetched = await repo.get_case("case-001")
    assert fetched is not None
    assert fetched.thread_id == "case-001"

    with pytest.raises(DuplicateReviewCaseError):
        await repo.create_case(
            thread_id="case-001",
            ticker="NVDA",
            analysis_payload={"sentiment": "BULLISH"},
            actor="analysis-graph",
        )


@pytest.mark.asyncio
async def test_concurrent_reviewers_only_one_decision_succeeds():
    """兩位審核者同時核准與駁回同一案件時，FOR UPDATE 須確保只有一位成功。"""
    db = FakePostgresDatabase()
    repo = PostgresReviewRepository(pool=db)
    await repo.create_case(
        thread_id="case-concurrent",
        ticker="2330.TW",
        analysis_payload={"sentiment": "BULLISH"},
        actor="analysis-graph",
    )

    results = await asyncio.gather(
        repo.decide_case(
            thread_id="case-concurrent",
            decision=ReviewDecision.APPROVE,
            reviewer="alice",
            note="核對原文無誤",
        ),
        repo.decide_case(
            thread_id="case-concurrent",
            decision=ReviewDecision.REJECT,
            reviewer="bob",
            note="等待二次確認",
        ),
        return_exceptions=True,
    )

    successes = [r for r in results if not isinstance(r, Exception)]
    errors = [r for r in results if isinstance(r, Exception)]

    assert len(successes) == 1
    assert len(errors) == 1
    assert isinstance(errors[0], ReviewAlreadyDecidedError)

    final_case = await repo.get_case("case-concurrent")
    assert final_case is not None
    assert final_case.status == successes[0].status
    assert final_case.reviewed_by == successes[0].reviewed_by
    # 稽核表只能有 CREATED + 唯一一次審核決定
    assert len(db.audit_logs) == 2


@pytest.mark.asyncio
async def test_decide_case_rolls_back_when_audit_log_fails():
    """交易中若稽核紀錄寫入失敗，案件狀態必須回滾維持 PENDING。"""
    db = FakePostgresDatabase()
    repo = PostgresReviewRepository(pool=db)
    await repo.create_case(
        thread_id="case-rollback",
        ticker="AAPL",
        analysis_payload={"sentiment": "NEUTRAL"},
        actor="analysis-graph",
    )

    db.fail_next_audit_insert = True

    with pytest.raises(RuntimeError, match="模擬稽核表寫入失敗"):
        await repo.decide_case(
            thread_id="case-rollback",
            decision=ReviewDecision.APPROVE,
            reviewer="alice",
        )

    case_after = await repo.get_case("case-rollback")
    assert case_after is not None
    assert case_after.status == ReviewStatus.PENDING
    assert case_after.reviewed_by is None
    assert len(db.audit_logs) == 1  # 仍只有 CREATED


@pytest.mark.asyncio
async def test_decide_missing_case_raises_not_found():
    """審核不存在的案件應拋出 ReviewCaseNotFoundError。"""
    db = FakePostgresDatabase()
    repo = PostgresReviewRepository(pool=db)

    with pytest.raises(ReviewCaseNotFoundError):
        await repo.decide_case(
            thread_id="missing-id",
            decision=ReviewDecision.REJECT,
            reviewer="bob",
        )
