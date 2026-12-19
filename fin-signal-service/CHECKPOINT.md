# 學習進度存檔與交接紀錄 (Checkpoint)

## 最新存檔：2026-12-20（Asia/Taipei）

### PostgreSQL 核心補課完成（本機 SQL／Repository／測試設計）

- 新增 `migrations/001_create_review_tables.sql`：以 DDL Transaction 建立 `review_cases`（`JSONB`、`NUMERIC(12, 4)`、`TIMESTAMPTZ`、`CHECK` 約束與 `WHERE status = 'PENDING'` 部分索引）及不可變的 `review_audit_logs`（外鍵 `REFERENCES review_cases(thread_id)`）。
- 新增 `src/fin_signal/review_store.py`：實作 `get_database_url()` 環境變數檢查、`AsyncPostgresPool` / `AsyncPostgresConnection` 協定（相容 `asyncpg` 風格），以及 `PostgresReviewRepository`（`create_case`、`get_case`、`decide_case` 搭配 `SELECT ... FOR UPDATE` 與原子 Transaction）。
- 新增 `tests/test_review_store.py`（6 項測試）：以模擬 MVCC 與列級鎖的記憶體連線驗證 Migration SQL、環境變數驗證、重複開案擋下、兩位審核者併發競爭（僅一人成功，另一人拋出 `ReviewAlreadyDecidedError`）以及寫入稽核表失敗時狀態回滾維持 `PENDING`。
- 驗證結果：Ruff 通過；全套 `74 passed, 1 skipped, 1 xfailed`（1 skipped 為未裝選用 `ml` 套件的 PyTorch 測試）。
- 概念檢核：已理解 Transaction 失敗自動回滾、Connection Pool 降延遲與控管連線上限、Async Driver、Migration 版控、環境變數與 `pg_dump`／WAL PITR 備份差異。
- 實作界線：本機已透過 Docker Desktop 實測 `postgres:16-alpine` 容器（`fin-signal-pg`），成功執行 `migrations/001_create_review_tables.sql`，並以真實 `asyncpg.create_pool()` 驗證開案與 `alice`/`bob` 併發審核（`FOR UPDATE` 精準擋下第二位審核者，稽核表僅留 2 筆紀錄）。
- 第 21 課 Docker 實機驗證補齊：成功 `docker build -t fin-signal-service:local .`、`docker run -p 8000:8000`，驗證非 root 使用者 `app` 與 `GET http://127.0.0.1:8000/health` 回傳 `{"status":"healthy","service":"fin-signal-service"}`。
- 下一步：可將最新變更推送至 GitHub 驗證遠端 **GitHub Actions CI** 與 **Branch Protection**，再進入 **第 23 課：作品集與展示**。

---

## 歷史存檔：2026-12-17（Asia/Taipei）

### 課程修正：補回 PostgreSQL 核心

- 第 15 課使用 SQLite 完成人工審核持久化，但先前沒有補正式環境常用的 PostgreSQL。使用者指出此缺口，需在第 23 課前補完。
- 內容包含 PostgreSQL 與 SQLite／MySQL 對照、資料表與型別、主鍵／外鍵／索引、transaction、併發與 row locking、連線池、async driver、migration、環境變數與備份觀念。
- 實作目標為保存人工審核案件與狀態，支援建立、查詢、核准／駁回的 transaction，並避免兩位審核者同時處理同一案件。
- 若目前主機缺少 PostgreSQL server，先完成 SQL、schema、repository 與測試設計，實際資料庫整合可跟 Docker／換機驗證一起補上。
- 下一步先完成 PostgreSQL 核心，再進入第 23～24 課。

---

## 歷史存檔：2026-12-17（PyTorch 補課）

### PyTorch 核心補課實作完成

- 新增獨立 ml 選用依賴，包含 torch>=2.7.0 與 numpy>=2.0.0；本機實際安裝 PyTorch 2.15.0、NumPy 2.5.5，Apple MPS 可用。正式 API 與 Docker 基本安裝不包含 ML 套件。
- 新增 pytorch_basics.py：Tensor 教學資料、DataLoader、Linear 三分類 nn.Module、CrossEntropyLoss、Adam、zero_grad、forward、backward、step、train／eval、no_grad、checkpoint 保存與載入。
- 新增 pytorch_sentiment_basics.py 可執行範例。本機 MPS 實測 loss 0.9162 降至 0.0275，驗證 100%，checkpoint 還原預測一致。資料刻意可分離，此數字只驗證流程，不代表金融模型品質。
- 新增 PyTorch 回歸測試，CPU 驗證 loss 下降、驗證正確與 checkpoint round trip；CI 另設 Python 3.13 PyTorch job 安裝 .[dev,ml]。
- 全套 69 passed、1 xfailed，Ruff 通過。下一步繼續逐段理解實作，再進入作品集。

---

## 歷史存檔：2026-12-16（課程修正）

### 課程修正：補回 PyTorch 核心實作

- 使用者指出第 18 課原規劃包含必要 PyTorch 操作，但先前因跳過大型模型實作而一併略過。這是課程缺口，需在第 23 課前補完。
- PyTorch 補課不需要等待其他主機，可先在目前 M3／CPU 或 MPS 上使用小型資料完成。
- 內容包含 Tensor、shape、dtype、device、Dataset／DataLoader、nn.Module、forward、loss、autograd／backward、optimizer、train／eval、訓練迴圈、checkpoint。
- 完成條件：建立一個小型三分類模型，能執行 forward、計算 loss、backward、optimizer step，分開訓練與驗證模式，並保存／載入權重。
- Qwen、LoRA、Docker 與遠端 CI 的大型或環境相關實測仍依原決定延後。下一步先完成 PyTorch 核心補課，再進入第 23～24 課。

---

## 歷史存檔：2026-12-16（換機接續決定）

### 環境延後實作清單

- 使用者確認目前主機不適合完成模型與部署實測，將在更換主機後一起接續。
- 待補順序：檢查新主機硬體與 Python／GPU 環境 → Qwen 基準 → LoRA／QLoRA 訓練 → Macro F1 與資源報告 → Docker build／run／health → GitHub Actions 遠端 CI 與 Branch Protection。
- 延後項目不視為失敗或已完成，也不在作品集與履歷中宣稱已有模型分數、模型權重、容器實測或遠端 CI 成功紀錄。
- 目前先完成第 23～24 課的作品集與面試準備，所有文字需清楚區分已實作、概念完成與待換機驗證。

---

## 歷史存檔：2026-12-16（第 22 課）

### 第 22 課進行中：CI 與版本紀錄

- 新增 .github/workflows/ci.yml，push、pull_request 與手動觸發，Python 3.11／3.13 矩陣，執行 Ruff 與 pytest；fail-fast=false 讓兩個版本都保留結果。
- CI 只安裝 .[dev] 並使用既有 Mock 測試，不注入或呼叫真實 Gemini API 金鑰。權限限制為 contents: read，重複分支執行會取消舊工作。
- 新增 examples/experiment_record.template.json，保存 Git commit、模型與資料 revision、授權狀態、提示詞、seed、LoRA 設定、環境、指標及限制；未實測指標保持 null。
- JSON 與 YAML 語法解析通過，Ruff 通過，全套 68 passed、1 xfailed。
- Workflow 尚未 push 到 GitHub 並實際執行，因此 Python 3.11／3.13 的遠端 CI 結果仍待確認。依賴尚無 lockfile，Git 操作目前也受本機 Xcode 授權未接受影響。
- 已理解 Branch Protection 必要檢查、pip cache 與 lockfile 的差異，以及 GitHub Actions 可進一步固定完整 commit SHA。第 22 課概念與設定完成，遠端 CI 和分支保護仍待驗證。
- 下一步第 23 課作品集與展示。

---

## 歷史存檔：2026-12-16（第 21 課）

### 第 21 課進行中：Docker 與可重現啟動

- 新增 Dockerfile，使用 python:3.13.16-slim-bookworm、正式 dependencies、非 root app 使用者、0.0.0.0:8000 Uvicorn 與標準函式庫 /health HEALTHCHECK。
- 新增 .dockerignore，排除 .env、Git、虛擬環境、快取、測試、教材、資料、模型、權重與 SQLite，避免金鑰及大型本機產物進入 Image。
- SPEC.md 新增 build、run、port mapping、健康檢查與啟動時環境變數說明，並註明 API 預設仍使用規則模式。
- Docker CLI 未安裝，無法實際 build／run Image。已確認 Docker Hub 存在 3.13.16-slim-bookworm 標籤，並以 Dockerfile 相同的 Uvicorn 入口在本機啟動，/health 回傳 200 與預期 JSON，再正常關閉。
- 全套 68 passed、1 xfailed，Ruff 通過。Python dependencies 仍採版本範圍，沒有完整 lockfile，因此容器尚未達到完全鎖定的可重現性。
- 已理解 Image 放程式、Volume／外部資料庫保存狀態、啟動時注入秘密、stdout／stderr 收集 log；SQLite 待審狀態若只放容器內會隨容器刪除。
- 已理解 SIGTERM 正常關閉、FastAPI lifespan 清理、CPU／記憶體限制，以及依模型實測啟動時間調整健康檢查 start-period。
- 第 21 課概念完成，實作設定已準備；原定 Docker build 與容器健康檢查仍因 CLI 未安裝而未完成。下一步第 22 課 CI 與版本紀錄。

---

## 歷史存檔：2026-12-16（第 20 課）

### 第 20 課概念學習完成：結果與限制

- 已理解只能報告實際執行的數據，設計、預期與實測結果必須分開；不得宣稱未執行的 Macro F1 改善。
- 結論需限定於本次資料、模型、LoRA 設定、訓練預算與測試集，單次失敗或成功不能推廣到所有金融情緒任務。
- 多 seed 結果需同時報告平均、範圍與穩定性，並查看各類別 F1、混淆矩陣、格式錯誤與失敗案例。
- 模型選擇需一起比較品質、訓練時間、推論延遲與記憶體。Macro F1 只代表情緒分類品質，不代表交易報酬或策略有效性。
- 第 18、19 課未執行模型推論與 LoRA 訓練，因此本課沒有實際結果可整理，也沒有交易回測。本課只完成結果解讀與限制概念。

---

## 歷史存檔：2026-12-16（第 19 課）

### 第 19 課概念學習完成：LoRA 延伸實驗

- 已理解 LoRA rank、alpha、dropout 與 target_modules 的角色，以及一次只調整主要變數的實驗設計。
- 第一輪概念實驗為 rank 4／alpha 8 與 rank 8／alpha 16，固定 dropout 0.05、q_proj／v_proj、seed 42，再以多個 seeds 檢查穩定性。
- 已理解 adapter 與 merged model 的保存差異、基礎模型版本追溯，以及 QLoRA 以量化基礎模型降低記憶體需求。
- 評估需同時記錄 Macro F1、各類別 F1、格式錯誤、訓練時間、推論延遲與資源用量，並保存失敗案例。
- 本課依使用者方向只完成概念，未執行 LoRA／QLoRA 訓練，沒有微調後分數或模型權重。

---

## 歷史存檔：2026-12-15（第 18 課）

### 第 18 課概念學習結束：基準評估

- 基礎模型選定 Qwen/Qwen2.5-0.5B-Instruct，基準與 LoRA 使用同一模型、提示、資料切分、解析器與指標。
- 新增 finetuning_evaluation.py，以固定對應表解析 BULLISH／BEARISH／NEUTRAL 及 POSITIVE／NEGATIVE 別名；說明文字或空字串記為格式錯誤。
- evaluate_sentiment_predictions 保存原始輸出與解析標籤，計算 Accuracy、各類別 F1、Macro F1、格式錯誤數及平均延遲。新增 9 項測試，全套 68 passed、1 xfailed，Ruff 通過。
- 尚未下載或執行 Qwen 模型，因此目前只有評估框架，尚無可重現的實際基準分數。
- 使用者決定本單元不繼續實作。已理解 Tokenizer、max_length、batch size、gradient accumulation、Epoch、learning rate、loss、overfitting、early stopping、checkpoint selection、固定提示詞與低隨機性推論。
- 第 18 課以「概念學習結束」保存。原完成條件要求可重現基準數據，目前尚未達成，因此不記錄任何 Qwen Macro F1、推論延遲或格式錯誤實測結果。

---

### 第 17 課核心設計完成：模型微調研究問題與資料切分

- 已選擇模型微調路線，任務為 BULLISH／BEARISH／NEUTRAL 金融新聞三分類，主要比較指標為 Macro F1。
- 硬體限制為 Apple M3、16 GB，單次訓練上限 30 分鐘。第一版規劃約 0.5B 模型、LoRA、最多約 2,000 筆、max length 256，正式設定依小批試跑調整。
- 已定義時間順序切分、event_group_id 整組分割、轉載去重、測試集隔離、混合訊息標註優先順序、雙人一致性檢查及授權閘門。
- 新增 FINETUNING_RESEARCH_PLAN.md，保存可驗證研究問題、硬體預算、標註規則、70／15／15 目標切分、評估方式與實驗前待確認事項。
- 使用者選擇 zhihangliu/alphavantage_financial_sentiment_news 作為暫定資料集。資料卡標示 MIT，20,000 筆且有 time 欄位；原始新聞權利與標籤來源說明不足，先標記 license_pending。
- 已知訓練分割 bearish 730、bullish 8,565、neutral 6,705，需審核類別不平衡、完整時間範圍、重複內容與 100 筆人工標籤品質。
- 新增 dataset_audit.py：以固定 seed 分層抽取 bearish 34、bullish 33、neutral 33，加入 human_label、agrees、review_reason，並彙整整體及各類別一致率。資料不足時明確報錯。
- 新增 create_label_audit.py，透過 Hugging Face rows API 隨機讀取資料頁，保留來源 split 與 row index，累積足夠三類後產生本機 CSV。
- 已實際建立 data/audits/alpha_label_audit.csv，共 100 筆，bearish 34、bullish 33、neutral 33，八個欄位完整，尚未填寫人工審核。修正 Git 忽略規則並以 git check-ignore 驗證 CSV 不會提交。
- 新增 5 項測試驗證抽樣數量、重現性、來源追溯、缺少類別與審核彙整；全套 59 passed、1 xfailed，Ruff 通過。
- 人工抽查依使用者要求在 23 筆停止，9 筆一致，暫時一致率約 39.1%。此結果只作概念練習，剩餘樣本未審核，資料集仍為暫定且 license_pending。
- 選定 Qwen/Qwen2.5-0.5B-Instruct 作為約 0.5B 基礎模型，資料卡標示 Apache 2.0。第 17 課已完成可驗證研究問題、硬體限制、標註規則、授權閘門與防洩漏切分設計；正式訓練仍須完成資料授權及品質驗收。

---

## 歷史存檔：2026-12-15（第 16 課）

### 第 16 課完成：流程追蹤、成本語意與完整 Graph 評估

- 已理解以 thread_id 區分案件，工具每次嘗試都要分別保存耗時、狀態與錯誤，包含先失敗後成功的完整歷程。
- AnalysisState 新增 tool_attempts_log。call_tool 使用 perf_counter 計算每次耗時，成功與例外皆追加 attempt、duration_ms、status、error。
- 新增回歸測試驗證第一次逾時、第二次成功時保留兩筆紀錄，原有工具成功、重試耗盡與人工審核流程維持正常。
- 人工審核前新增 prepare_review 節點，把第一次送審的 UTC 時間寫入 review_requested_at，再進入 interrupt。恢復時以原時間計算 review_waiting_ms，避免 human_review 重跑時覆蓋開始時間。
- now_fn 可注入固定時間供測試使用。新增測試驗證送審狀態已保存時間、恢復後仍保留原值，並正確計算 3500 ms。
- node_traces 依序追加 fetch_data、analyze、format_output 的 duration_ms、status、error。分析函式包含注入版本都由非同步包裝層 await 並計時。
- fetch_data 或 analyze 發生例外時保存 failed 紀錄並安全降級，分析失敗以 analysis_result=None 進入既有「無法產生分析報告」流程。perf_counter_fn 可注入固定單調時間供測試。
- 新增成功順序與固定耗時測試，以及分析例外追蹤與降級測試。test_graph.py 17 passed；全套 50 passed、1 xfailed；修改檔案 Ruff 通過。
- 新增 graph_evaluation.py 的 summarize_graph_run，輸出一般節點總耗時、最慢節點、失敗節點、工具嘗試次數與耗時，以及獨立的人工等待時間。空追蹤也能安全回傳零值與 None。
- 彙整測試確認一般節點 62 ms、工具 11 ms 與人工等待 8 小時分開計算。全套 52 passed、1 xfailed；相關檔案 Ruff 通過。
- AnalysisState 新增 analysis_mode 與可選 model_usage。預設規則模式明確回報 input_tokens=0、output_tokens=0、model_cost_usd=0.0；LLM 已呼叫但缺少用量時回報 None，已知用量則由 model_usage 帶入摘要。
- 新增真實預設 Graph 的端到端摘要測試，確認規則模式零成本、節點摘要可用且無失敗；另測試 LLM 未知用量維持 None。全套 54 passed、1 xfailed；相關檔案 Ruff 通過。
- 已符合第 16 課完成條件：能記錄節點耗時、工具重試、錯誤、人工等待與成本語意，找出最慢／失敗節點，並以完整 Graph State 驗證摘要。下一步第 17 課選擇延伸專題路線並定義研究問題與資料切分。

---

## 歷史存檔：2026-12-14（Asia/Taipei）

### 第 15 課核心實作完成：人工審核、暫停與跨程序恢復

- 已理解 State／執行位置保存、thread_id、interrupt 與 Command(resume=...)，以及記憶體保存隨程序結束消失，跨重啟恢復需要資料庫。
- build_analysis_graph 新增可選 require_review 與注入 checkpointer。啟用審核後，所有原本通往輸出的路徑先進 human_review，核准產生報告，駁回直接 END 並保留分析結果與 approved=False。
- interrupt 提供 JSON 相容的新聞、分析結果與工具狀態，恢復值要求 bool。每件新案件使用獨立 thread_id，恢復同一案件使用原 ID。
- TDD：新增測試先得到 4 failed、7 passed，再實作至全套 44 passed、1 xfailed。修改檔案 Ruff 通過。使用 fin-signal-service/.venv/bin/python，環境已有 langgraph 與 google-genai。
- 後續新增 langgraph-checkpoint-sqlite 依賴與 examples/review_sqlite.py，以 AsyncSqliteSaver 管理非同步連線，提供 start／approve／reject。新案拒絕重用已有 thread_id，恢復前檢查待審 interrupt。
- 兩項新增測試先在獨立 Python 子程序送審，程序結束後由新 Graph／新連線恢復，核對新聞、分析結果與待執行節點，驗證核准／駁回、其他 thread 隔離，以及恢復不重抓新聞。
- 最新全套 46 passed、1 xfailed，修改程式 Ruff 通過。已具備持久化、暫停及恢復的核心完成條件，第 15 課實作標記完成。
- 下次先閱讀 SQLite 範例，確認同資料庫與同 thread_id 的使用，再接第 16 課流程追蹤與評估。

---

## 歷史存檔：2026-12-10（Asia/Taipei）

### 目前接續位置：第 14 課完成，進入第 15 課人工審核與恢復

- 第 13 課「State、Node 與 Edge」已完成實作：以 LangGraph 建立 `build_analysis_graph` 直線流程 `START → fetch_data → analyze → format_output → END`，定義 `AnalysisState`（TypedDict, total=False）、三個 Node、固定 Normal Edge。
- 複用既有 `SignalAnalysisService`（規則模式預設），未呼叫真實 Gemini；news_fetcher、service 與 analyze_node 可注入。
- 加深練習（TDD）：發現 `format_output` 用 `state["analysis_result"]` 在 analyze 未回傳該 key 時會 KeyError；先寫失敗測試 `test_graph_degrades_when_analyze_missing_result`（RED），再改 `state.get(...)` 安全降級（GREEN）。新增 `analyze_node` 注入參數以利測試與替換分析步驟。
- 驗證：test_graph.py 3 passed；全套 36 passed、1 xfailed；Ruff All checks passed。未呼叫真實模型。
- 實作界線：仍為固定直線 Graph，無條件分支、無循環、無工具呼叫、無人工暫停。pyproject.toml 新增 `langgraph>=0.2.0` 依賴。不是多 Agent 系統。
- 下次接第 14 課：把 fetch_data 出去的 Normal Edge 換成 Conditional Edge（`add_conditional_edges`），依 `news_text` 是否為空決定走 analyze 或直接 format_output。
- 第 14 課「條件路由與工具呼叫」已完成實作（Part 1＋Part 2，全程 TDD）：
- Part 1 條件路由：加 `route_after_fetch`，把 `fetch_data` 出去的 Normal Edge 換成 `add_conditional_edges`，依 `news_text` 空不空決定走 analyze 或直接 format_output。空新聞不再因 `content` 驗證失敗而崩潰。
- Part 2 工具呼叫與上限：加 `call_tool` 節點（注入 `tool_fn`）、`route_after_analyze`（依信心高低）、`route_after_tool`（成功/可重試/耗盡）。`call_tool → call_tool` self-loop 為重試循環；`max_attempts` 為節點層上限，`recursion_limit`（invoke config）為 graph 框架層安全網（已驗證 `GraphRecursionError`）。
- 三條路徑全部達標：資料足夠、資料不足、工具失敗；另加工具成功與 recursion_limit 安全網測試。
- 驗證：test_graph.py 7 passed；全套 40 passed、1 xfailed；Ruff All checks passed。未呼叫真實模型。
- 實作界線：工具為注入的純函式，非 LangChain `@tool`/LLM 自主呼叫；非多 Agent 系統；補強結果只接在報告後未重新推論。
- 下次接第 15 課：人工審核與恢復（持久化狀態、暫停與恢復，如 interrupt_before/checkpointer）。

---

## 歷史存檔：2026-12-03（Asia/Taipei）

### 目前接續位置：先複習第 1～12 課，暫停第 13 課

- 課堂已確認第 12 課核心學習完成；使用者要求先補齊網頁版重點與先前題目，方便火車上複習。第 13 課只介紹 State／Node／Edge，未實作。
- 新增 book/review-01-12.html：12 課、40 題、可展開參考解答、前後評估結果、已實作與設計示例界線。
- 支援搜尋、標準／大／特大字級、日夜閱讀、逐課閱讀標記與書籤、單一 HTML 離線下載（含目前閱讀狀態）、列印／PDF。沒有整站離線快取。
- 首頁加入明顯入口與側欄連結，Markdown 及首頁匯出原文已同步最新接續位置；不覆蓋原課表使用者勾選。
- Pages workflow 改為複製整個 book 目錄，確保新手冊能發布。尚未提交、推送或確認線上更新。
- 驗證：12 課／40 題、唯一 ID、錨點與無外部資源檢查；兩頁 JS 語法檢查；DOM 環境實測展開收起、搜尋重置、閱讀標記、書籤、底色及離線下載內含狀態。未進行真實瀏覽器視覺檢查，本次未修改 Python 服務。
- 下次依使用者複習需求接續，不自動開始第 13 課。


### 本日後續：第 12 課期間篩選改善比較

- 使用者理解期間篩選不能解決同期間指標不符，也理解一項改善不必使所有指標達到 100%。
- 已實作可選 fiscal_period，於 Top-K 前篩選；未指定仍保持原行為。評估新增 --filter-period，要求每題明確提供期間，不做自然語言期間解析。
- 相同四題、人工向量、K=1、門檻 0.6：無答案題正確拒答由 0/2 升至 1/2；有答案題 Recall@1 維持 100%、錯誤拒答維持 0%。完整 before/after 保存在 examples/rag_period_comparison.json。
- 年份不符題已拒答；缺少 EPS 題仍錯用營收，保留此限制。新增回歸測試驗證效果、Top-K 前篩選及未指定期間時報錯；RAG 相關共 9 passed，修改檔案 Ruff 通過。未呼叫模型或重跑完整套件。
- 第 12 課已具備固定基準、實作改善、同題前後結果與失敗分析，完成本次核心實作比較。下次先請使用者說明「為何拒答率只到 50%、另一題為何沒改善」，確認理解後再確認本課通關並接第 13 課；不重複實作。


- 課堂從目標價語意核對延伸至資料使用條件；使用者能辨認目前有效／舊報價、不同券商分開保存、不能自行補券商或幣別、報告日期與新聞日期有別。
- 待複習：完整引文仍可能被模型解讀錯；not_found 與 needs_review 不同；人工更新不能覆蓋而不留歷史。使用者在後續簡化題目能正確判斷。
- 已理解未知欄位保留待確認、幣別／日期不符條件不參與平均、同報告轉載算一次、同券商採最新修正版。
- 使用者正確算出乙 1350、丙 1250，平均 1300；授權將案例落成測試與彙整邏輯。
- 新增 target_price_summary.py 與 test_target_price_summary.py：獨立已確認資料彙整、報告 ID 去重、同券商最新版本、時間窗與證券／幣別篩選，矛盾資料拒絕任意選取。尚未整合 API 或新聞語意驗證。
- 4 項新增測試通過；含證據與 RAG 的相關測試共 21 passed、1 xfailed（傳聞驗證仍未修復）。新模組 Ruff 檢查與格式化已執行。未呼叫模型 API，未重新確認全套測試。
- 下次先閱讀核心測試：為什麼先 assert 選中的報告 IDs，再 assert 平均 1300？接著逐步解說去重與最新版本選擇；不需重新開始概念問答。實作界線見 examples/README.md。
- 課堂曾暫停處理 Pages artifact 問題，使用者已確認部署恢復。

---

## 歷史存檔：2026-12-02（Asia/Taipei）

### 本日後續：目標價證據複習與失敗案例

- 已複習營收與目標價的差別、舊／新目標價、未證實傳聞、多券商獨立資料、原文抽取與衍生平均值的區別。
- 使用者能辨識目前有效目標價及多券商應分筆保留；補充幣別不同不能直接平均，ADR 還需股份換算比例。使用者最初想把來源未確認的 50 美元換匯納入，已釐清應先核對來源。
- 使用者正確理解「引文存在、數字一致」無法攔截未證實傳聞。
- 新增第四筆 target_price_cases.json 案例，人工預期 null；新增 strict xfail 測試，展示現有驗證錯誤接受傳聞的缺口，未修改驗證邏輯。
- 證據測試 10 passed、1 xfailed，該測試檔 Ruff 通過；未呼叫真實模型。xfail 是已知未修復行為，不代表已能拒絕傳聞。
- 下次先討論來源確認與否定語意的驗證策略，避免粗略關鍵字誤擋澄清新聞；RAG 評估仍可接續下方紀錄。


第 12 課：完成概念複習，開始固定案例與評估程式實作，尚未整課通關。

- 使用者能辨認 Rerank 無法救回未檢索段落、年份不符不能當證據、高相似度仍可能應拒答；正確算出 3/4 與 2/6 的拒答比例，並說明提高門檻的取捨。
- 補充複習：「有所提升」不足以回答毛利率具體數字，應交代缺少數值。
- 新增 `examples/rag_cases.json`、`src/fin_signal/rag_evaluation.py`、`tests/test_rag_evaluation.py`；執行與結果說明見 `examples/README.md`。
- 四筆虛構案例與人工向量；門檻 0.6 / 0.8 的有答案題平均 Recall@1 均為 100%，正確拒答率均為 0%，錯誤拒答率分別為 0% / 50%。這是教學結果，不是真實模型品質。
- RAG 與評估測試共 7 項通過；新增檔案 Ruff 通過。全套測試收集因系統環境缺少 google-genai 失敗，既有兩處虛擬環境 Python 也無法執行；未呼叫模型 API。
- 下次從逐題輸出開始：解釋為何毛利率題被 0.8 門檻擋下，而年份不符與缺少 EPS 仍被接受。評估尚未包含回答正確性；Hybrid Search / RRF / Rerank 仍未實作。

---

## 歷史存檔：2026-11-27（Asia/Taipei）

**目前位置：第 12 課「評估與改善 RAG」概念學習中，尚未完成實作與評估，不標記通關。**

### 本次已介紹

- 分開評估檢索品質與回答品質；相似度高不代表段落包含答案，也不代表模型回答正確。
- Recall@K = 前 K 筆中找到的相關段落數 ÷ 全部應找到的相關段落數。
- Precision@K = 前 K 筆中找到的相關段落數 ÷ 實際取回的 K 筆；本次例子皆有足夠候選。
- 範例：人工標註相關段落為 A、B；前 3 筆 A、C、D，Recall@3 = 50%；前 5 筆 A、C、D、B、E，Recall@5 = 100%、Precision@5 = 40%。
- 增加 K 可能提高召回率，但也增加無關內容、Token 成本與處理時間，不能直接說提高答案準確率。
- Rerank 只重排收到的候選段落，無法找回未進入候選集合的 B。
- Hybrid Search 合併向量與關鍵字搜尋結果；兩種原始分數的尺度不同，不宜直接比較。
- RRF 根據排名融合結果：各搜尋中的得分為 `1 / (60 + rank)`，再對同一段落加總；60 是常見可調設定。RRF 與逐段判斷相關性的 Rerank 是不同步驟。

### 實際問答與理解狀態

- 使用者回答「增加 K 可以提高準確率」；已說明召回率與答案準確率的差別，尚待獨立作答確認。
- 使用者認為只留 A、B「超級準」；已補充這是已知標註的示例，實際 Reranker 也可能出錯。
- 問「初步檢索沒找到 B，Rerank 能救回來嗎？」使用者回答「有」；已更正為不能，使用者回覆「了解了」。
- RRF 已介紹，尚未完成理解檢核。

### 下次直接接續

先問尚未作答的題目：**「如果某段落在兩種搜尋都排名第一，是否就能保證它包含正確答案？」**

參考重點：不能；排名融合仍是相關性線索，需要核對公司、期間、財務指標及段落是否實際支持答案。接著用少量固定題目與人工標註的相關 chunk IDs 練習計算 Recall@K、Precision@K，再建立可重現的檢索評估基準；有基準後才決定是否加入 Hybrid Search 或 Rerank。

### 實作與驗證界線

- 本次只進行教學並保存紀錄，未修改服務程式、未執行測試、未呼叫真實模型。
- 目前 RAG 仍為呼叫端提供向量的記憶體檢索與文字段落組合，尚未接入真實 Embedding 或 LLM 回答生成。
- 相似度門檻是拒答規則，不能保證資訊充分或完全消除幻覺。
- 以下 11/25 的通關與測試數量為歷史存檔，本次未重新驗證；第 12 課仍未完成。

---

## 歷史存檔：2026-11-25

**存檔時間**：2026-11-25 23:53 (Taipei Time)  
**重大里程碑**：🎉 **第 11 課「有依據的財報問答（RAG Citation & Refusal Guard）」TDD 全綠！全專案 23 項測試通過！**

---

## 📍 最新學習進度地圖：11 / 24 課（完成率 45.8%）

```text
【第一階段：Python 與服務測試基礎】（第 1～4 課）➔ 【✅ 全部通關】
【第二階段：模型 API 與結構化輸出】（第 5～8 課）➔ 【✅ 全部通關】

【第三階段：財報 RAG 與品質評估】（第 9～12 課）➔ 【🔥 即將通關第三階段！】
├── ✅ 第 9 課：財報資料與切塊（Financial Chunking & Metadata 來源追溯）
├── ✅ 第 10 課：向量嵌入（Embedding）與向量資料庫檢索（Vector Search & Cosine Similarity）
├── ✅ 第 11 課：有依據的財報問答（RAG Citation 來源頁碼引用 & 資料不足拒答防護）
└── ⏳ 第 12 課：評估與改善 RAG（RAG 檢索評估、混合檢索 Hybrid Search 與 Rerank）👈【下一步！】
```

---

## 🏆 第 11 課完成的核心架構與亮點（面試必聊）

1. **金融問答強型別資料契約 (`FinancialQAResponse`)**：
   - 包含 `answer`, `is_sufficient`, `source_pages`, `citations`。
   - 杜絕模糊不清的回答，精準標記引用的 PDF 頁碼。

2. **拒答防護機制（Confidence / Refusal Guard）**：
   - 設定相似度安全門檻（`min_similarity_threshold: float = 0.6`）。
   - 檢索無結果或最高分低於門檻時，回傳 `is_sufficient=False` 與「資料不足無法回答」。此規則不能保證高分段落包含答案，也不能保證消除幻覺（2026-11-27 更正原紀錄的過度宣稱）。

3. **測試與工程品質**：
   - 全專案 **23 項單元與整合測試全數通過（23 passed in 2.20s）**。
   - Ruff 檢查 0 Error 100% 通過。
