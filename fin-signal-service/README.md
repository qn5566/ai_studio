# Fin Signal Service

## 可追溯的金融新聞情緒分析平台

將金融新聞轉換為結構化的市場情緒訊號，並提供流程追蹤、人工審核與持久化保存，供後續股市研究與評估使用。

> 本專案目前提供新聞分析工程流程，不宣稱能預測股價或保證投資報酬。

## 產品介紹

Fin Signal Service 是一套面向金融研究與新聞分析團隊的開源服務範例。它將金融新聞分類為看多、看空或中性，輸出結構化分析結果，並提供可追溯的流程紀錄、人工審核與資料保存能力。

系統採用 FastAPI 提供 API，透過 LangGraph 管理資料擷取、分析、工具重試與人工審核流程；需要確認時，流程可以暫停、保存狀態，待審核者核准或駁回後再恢復。審核資料可保存到 SQLite 或 PostgreSQL，並可透過 Docker 部署。

這套服務以實際團隊導入情境為設計目標，適合作為金融新聞研究、內部分析工具或後續模型實驗的基礎。Qwen 基準與 LoRA 微調屬於後續實驗項目，不在目前版本宣稱已完成。

## 主要功能

- `BULLISH`、`BEARISH`、`NEUTRAL` 金融新聞情緒分類
- FastAPI API 與 Pydantic 輸入驗證
- LangGraph 條件路由、工具重試與執行追蹤
- 人工審核、暫停與跨程序恢復
- SQLite 與 PostgreSQL 審核資料保存
- Docker 啟動與健康檢查
- pytest 測試與 Ruff 程式品質檢查

## 資料流程

```mermaid
flowchart LR
    A[金融新聞] --> B[FastAPI API]
    B --> C[LangGraph 流程]
    C --> D[資料擷取與分析]
    D --> E{需要人工審核?}
    E -->|否| F[結構化結果]
    E -->|是| G[Human Review]
    G -->|核准| F
    G -->|駁回| H[保存駁回紀錄]
    F --> I[SQLite / PostgreSQL]
    H --> I
```

## 快速開始

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m uvicorn fin_signal.main:app --reload --port 9000
```

在另一個終端確認健康狀態：

```bash
curl http://localhost:9000/health
```

預期回應：

```json
{"status":"healthy","service":"fin-signal-service"}
```

API 文件可於 `http://localhost:9000/docs` 查看。

## Docker

```bash
docker build -t fin-signal-service:local .
docker run --rm --name fin-signal-service -p 9000:8000 fin-signal-service:local
```

## 測試與品質檢查

```bash
python -m pytest -q
ruff check .
```

## 已驗證成果

- 完整測試：`74 passed, 1 skipped, 1 xfailed`
- Ruff：通過
- Docker：已實際 build、run，`/health` 回傳 healthy
- PostgreSQL：已實測 schema、transaction 與併發人工審核
- PyTorch：完成小型三分類訓練、驗證與 checkpoint 還原

## 目前限制

- Qwen 基準推論尚未實測。
- LoRA／QLoRA 訓練尚未實測，沒有可宣稱的 Macro F1 改善結果。
- 新聞資料集的原始內容授權仍待確認。
- GitHub Actions 遠端執行與 Branch Protection 尚待驗證。

## 相關文件

- [系統規格](SPEC.md)
- [學習與開發進度](LEARNING_PROGRESS.md)
- [交接檢查點](CHECKPOINT.md)
