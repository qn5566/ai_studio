# AI Studio

AI Studio 是一個以金融 AI 應用為主題的開發 workspace，目前的主要產品專案是 [`fin-signal-service`](fin-signal-service/)。

## Fin Signal Service

### 可追溯的金融新聞情緒分析平台

Fin Signal Service 是一套面向金融研究與新聞分析團隊的開源服務範例。它將金融新聞轉換為 `BULLISH`、`BEARISH` 或 `NEUTRAL` 等結構化市場情緒訊號，並提供流程追蹤、人工審核與持久化保存能力。

這套服務以實際團隊導入情境為設計目標，可作為金融新聞研究、內部分析工具或後續模型實驗的基礎。它不宣稱能預測股價或保證投資報酬。

## 系統如何運作

```mermaid
flowchart TB
    U[研究人員或內部系統] --> A[FastAPI API]
    A --> G[LangGraph 分析流程]
    G --> N[金融新聞擷取]
    N --> S[情緒與事件分析]
    S --> R{需要人工審核?}
    R -->|否| O[結構化市場訊號]
    R -->|是| H[Human Review]
    H -->|核准| O
    H -->|駁回| X[駁回結果與原因]
    O --> DB[(SQLite / PostgreSQL)]
    X --> DB
    DB --> A
```

## 產品能力

- 金融新聞情緒分類：`BULLISH`、`BEARISH`、`NEUTRAL`
- FastAPI API 與 Pydantic 輸入驗證
- LangGraph 條件路由、工具重試與執行追蹤
- 人工審核、暫停與跨程序恢復
- SQLite 與 PostgreSQL 審核資料保存
- Docker 可重現啟動與健康檢查
- pytest 自動化測試與 Ruff 程式品質檢查

## 技術架構

```text
使用者／內部系統
        │ HTTP
        ▼
FastAPI + Pydantic
        │
        ▼
LangGraph workflow
  ├── 新聞擷取
  ├── 情緒／事件分析
  ├── 工具重試與錯誤追蹤
  └── 人工審核與恢復
        │
        ▼
SQLite / PostgreSQL
        │
        ▼
結構化分析結果與稽核紀錄
```

## 快速開始

請進入產品目錄閱讀完整文件：

```bash
cd fin-signal-service
```

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m uvicorn fin_signal.main:app --reload --port 9000
```

健康檢查：

```bash
curl http://localhost:9000/health
```

## 相關文件

- [產品 README](fin-signal-service/README.md)
- [系統規格](fin-signal-service/SPEC.md)
- [學習與開發進度](fin-signal-service/LEARNING_PROGRESS.md)
- [交接檢查點](fin-signal-service/CHECKPOINT.md)

## 驗證狀態

- 完整測試：`74 passed, 1 skipped, 1 xfailed`
- Ruff：通過
- Docker：已實際 build、run 並確認健康檢查
- PostgreSQL：已實測 schema、transaction 與併發人工審核
- Qwen 基準與 LoRA 微調：規劃完成，尚未在目前主機實測
