# 第 23 課　作品集與展示

展示目標是讓觀眾在三分鐘內看懂新聞分析、人工審核如何恢復，以及如何防止兩人覆蓋彼此的決定。三段各自執行。

## 1. 用 Docker Desktop 展示 API

從 `fin-signal-service` 執行。已有映像時可直接執行第二行。

```sh
docker build -t fin-signal-service:local .
docker run --rm -p 127.0.0.1:8000:8000 fin-signal-service:local
```

另開終端機送出一筆示範新聞。

```sh
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8000/api/v1/signals/analyze \
  -H 'Content-Type: application/json' \
  -d '{"ticker":"AAPL","headline":"Apple earnings beat expectations","content":"Apple reported strong earnings and revenue growth.","source":"DEMO"}'
```

這次實測回傳 `BULLISH`、`EARNINGS`、分數 `0.6`。這是規則模式對示範文字的結果，沒有呼叫模型。

## 2. 展示 LangGraph 暫停與恢復

```sh
demo_dir=$(mktemp -d)
.venv/bin/python examples/review_sqlite.py start \
  --db "$demo_dir/review.sqlite" --thread-id lesson-23 --ticker AAPL
.venv/bin/python examples/review_sqlite.py approve \
  --db "$demo_dir/review.sqlite" --thread-id lesson-23
```

第一個程序結束前保存待審狀態。第二個程序使用同一份資料庫與 `thread_id` 恢復，實測輸出 AAPL 的報告。此範例使用 Graph 內建示範資料，和第一段的 HTTP 請求各自獨立。此次恢復成功，LangGraph 另有警告指出未明確註冊的資料型別未來可能無法反序列化。

## 3. 在 DBeaver 展示真實 PostgreSQL 稽核

在本機 `fin_signal_dev` 執行以下唯讀查詢，查看先前併發測試留下的案件與稽核紀錄。

```sql
SELECT c.thread_id, c.status, c.reviewed_by, a.action, a.actor
FROM review_cases AS c
JOIN review_audit_logs AS a USING (thread_id)
WHERE c.thread_id LIKE 'setup-smoke-%'
ORDER BY c.thread_id, a.id;
```

先前同一案件由兩位審核者同時嘗試核准，只有一人成功。行鎖讓審核者依序讀取同一筆資料，狀態檢查阻止後到者覆蓋，交易則讓狀態和稽核紀錄一起提交。

## 展示時說清楚目前界線

HTTP 路由直接呼叫分析服務。SQLite 範例負責 Graph 的恢復，PostgreSQL repository 負責案件和審核稽核。把三段整合成單一 HTTP 審核流程仍待實作。分類訊號用於分析展示，交易績效要透過另外的回測來衡量。
