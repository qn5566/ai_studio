-- Migration 001: 人工審核案件主表與不可變稽核歷程表（PostgreSQL）
-- 注意：PostgreSQL 支援 DDL Transaction，整份 migration 可包在 BEGIN / COMMIT 內原子執行。

BEGIN;

CREATE TABLE IF NOT EXISTS review_cases (
    thread_id TEXT PRIMARY KEY,
    ticker VARCHAR(16) NOT NULL,
    status VARCHAR(16) NOT NULL DEFAULT 'PENDING'
        CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED')),
    analysis_payload JSONB NOT NULL,
    target_price NUMERIC(12, 4)
        CHECK (target_price IS NULL OR target_price >= 0),
    reviewed_by VARCHAR(64),
    review_note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    reviewed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS review_audit_logs (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    thread_id TEXT NOT NULL REFERENCES review_cases(thread_id) ON DELETE RESTRICT,
    action VARCHAR(16) NOT NULL
        CHECK (action IN ('CREATED', 'APPROVED', 'REJECTED')),
    actor VARCHAR(64) NOT NULL,
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 部分索引（Partial Index）：儀表板最常查「待審核案件」，只索引 PENDING 列可大幅縮小索引體積
CREATE INDEX IF NOT EXISTS idx_review_cases_pending_created_at
    ON review_cases (created_at ASC)
    WHERE status = 'PENDING';

-- 案件稽核歷程查詢索引
CREATE INDEX IF NOT EXISTS idx_review_audit_logs_thread_created_at
    ON review_audit_logs (thread_id, created_at ASC);

COMMIT;
