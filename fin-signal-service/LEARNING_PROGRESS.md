# 金融 AI 開發：課程與學習進度

最後更新：2026-12-20

## 最新學習接續位置

**PostgreSQL 真實連庫與 Docker 實機驗證皆已完成！下一步可推送 GitHub 驗證遠端 CI 與 Branch Protection，再進入第 23 課：作品集與展示。**

- 2026-12-20 Docker 與真實 PostgreSQL 實機驗證完成：已在本機 Docker Desktop 完成 `docker build -t fin-signal-service:local .`、`docker run`（非 root `app`、`/health` 回傳 200 healthy），並以 `postgres:16-alpine` 容器執行 `001_create_review_tables.sql` 及 `asyncpg` 併發審核實測通過。
- 2026-12-20 PostgreSQL 補課實作：新增 `migrations/001_create_review_tables.sql`、`src/fin_signal/review_store.py` 與 `tests/test_review_store.py`（6 項測試驗證約束、部分索引、`DATABASE_URL`、`SELECT ... FOR UPDATE` 併發防呆與 Transaction 回滾）；全套 74 passed、1 skipped、1 xfailed，Ruff 通過。

- 2026-12-17 PostgreSQL 課程缺口修正：第 15 課只有 SQLite 持久化，新增正式環境資料庫補課，涵蓋 schema、索引、transaction、併發鎖、連線池、async driver、migration 與人工審核案件設計。

- 2026-12-17 PyTorch 實作：獨立 ml 依賴、MPS 可用；完成小型三分類模型、DataLoader、loss、backward、optimizer、train／eval 與 checkpoint。MPS 教學資料 loss 0.9162→0.0275、驗證 100%、還原預測一致；只驗證流程。全套 69 passed、1 xfailed，Ruff 通過。

- 2026-12-16 課程缺口修正：第 18 課原規劃的必要 PyTorch 操作先前被略過。新增第 23 課前補課，涵蓋 Tensor、device、DataLoader、nn.Module、loss、autograd、optimizer、訓練／驗證模式與 checkpoint；完成條件為可執行的小型三分類訓練流程。

- 2026-12-16 換機接續決定：待新主機完成 Qwen 基準、LoRA／QLoRA、Macro F1 與資源實測、Docker build／run／health、遠端 GitHub Actions 與 Branch Protection。現階段不宣稱這些項目已實測完成。

- 2026-12-16 第 22 課實作：新增 push／PR／手動觸發的 Python 3.11、3.13 CI，執行 Ruff 與 pytest，不使用真實 Gemini 金鑰；新增實驗紀錄 JSON 範本。YAML／JSON 解析通過，全套 68 passed、1 xfailed。遠端 CI 尚未執行。
- 2026-12-16 第 22 課概念完成：理解必要 status checks、Branch Protection、cache／lockfile 差異與 Actions SHA 固定。設定已完成，遠端 workflow 與分支保護仍待確認。

- 2026-12-16 第 21 課實作：Python 3.13.16 slim、非 root、正式依賴、Uvicorn、HEALTHCHECK、秘密與大型檔案排除。Docker Hub 標籤存在，本機相同入口 /health 200；全套 68 passed、1 xfailed，Ruff 通過。Docker 容器與完整 dependency lock 尚未驗證。
- 2026-12-16 第 21 課概念完成：理解 Volume／外部資料庫持久化、秘密注入、log 收集、SIGTERM 與 lifespan、資源限制及健康檢查啟動寬限。Docker 實機驗證仍待補。

- 2026-12-16 第 20 課概念完成：區分設計、預期與實測結果；限制結論適用範圍；評估多 seed 穩定性、各類別指標、延遲與資源。Macro F1 只代表分類品質，不等於交易績效。因未執行模型與 LoRA，本課沒有實際分數或回測結果。

- 2026-12-16 第 19 課概念完成：理解 rank、alpha、dropout、target modules、seed、adapter／merged model、QLoRA 與受控實驗矩陣；評估需包含品質、時間、資源與失敗案例。未執行實際微調，沒有模型權重或實驗分數。

- 2026-12-15 第 18 課起點：選定 Qwen/Qwen2.5-0.5B-Instruct；固定標籤對應，保存原始輸出，計算 Accuracy、各類別 F1、Macro F1、格式錯誤與延遲。全套 68 passed、1 xfailed，Ruff 通過。尚未下載或執行模型。
- 2026-12-15 第 18 課結束：已理解 Tokenizer、序列截斷、有效 batch、Epoch、learning rate、loss、overfitting、early stopping、最佳 checkpoint 與固定推論條件。使用者決定跳過實際模型執行，因此沒有可重現的基準分數，本課不標記完整實作通關。
- 微調核心複習句：「我使用 Qwen2.5-0.5B-Instruct 作為基礎模型，以 LoRA 進行金融新聞情緒分類微調，並在固定測試集上使用 Macro F1 比較微調前後的表現。」角色對應為 Qwen＝基礎模型、LoRA＝微調方法、Macro F1＝評估指標。

- 2026-12-15 第 17 課研究設計：金融新聞三分類 LoRA 對比未微調基準，以 Macro F1 評估；Apple M3／16 GB、單次 30 分鐘、最多約 2,000 筆。已定義標註、事件分組、時間切分與授權要求，詳見 FINETUNING_RESEARCH_PLAN.md。資料集與基礎模型尚待選定。
- 2026-12-15 暫定資料集：zhihangliu/alphavantage_financial_sentiment_news，20,000 筆並含時間欄位，資料卡標示 MIT。原始新聞權利與標籤來源待核對，已知類別明顯不平衡，正式訓練前抽查 100 筆。
- 2026-12-15 標籤抽查工具：固定 seed 分層抽取 bearish／bullish／neutral 為 34／33／33，產生人工審核欄位並彙整各類別一致率；全套 58 passed、1 xfailed，Ruff 通過。待接入實際資料後進行 100 筆審核。
- 2026-12-15 實際抽查檔：透過 Hugging Face rows API 建立本機 100 筆 CSV，保留 split 與 row index；類別為 34／33／33，人工欄位尚未填寫。CSV 已確認受 Git 忽略。全套 59 passed、1 xfailed。

- 2026-12-15 第 16 課進行中：tool_attempts_log 保留每次工具呼叫的 attempt、duration_ms、status、error，驗證第一次逾時與第二次成功皆有紀錄。prepare_review 在 interrupt 前保存 review_requested_at，恢復後計算 review_waiting_ms；固定時鐘測試驗證 3500 ms。全套 48 passed、1 xfailed，修改檔案 Ruff 通過。
- 2026-12-15 一般節點追蹤：node_traces 依序保存 fetch_data、analyze、format_output 的耗時、狀態與錯誤；分析例外保存紀錄並以 None 安全降級。全套 50 passed、1 xfailed，修改檔案 Ruff 通過。
- 2026-12-15 追蹤摘要：summarize_graph_run 分開彙整一般節點總耗時、最慢與失敗節點、工具耗時及人工等待時間，並處理空紀錄。全套 52 passed、1 xfailed，相關檔案 Ruff 通過。
- 2026-12-15 第 16 課完成：規則模式 Token／成本明確為零，LLM 用量未知為 None，已知 model_usage 可帶入摘要；真實預設 Graph 端到端摘要測試通過。全套 54 passed、1 xfailed，相關檔案 Ruff 通過。

- 2026-12-14 第 15 課核心實作完成：可選人工審核、interrupt 暫停與 Command 恢復，InMemorySaver 與 SQLite 驗證等待／核准／駁回，獨立程序結束後仍能恢復。全套 46 passed、1 xfailed，修改程式 Ruff 通過。

- [金融 AI 專案總複習](book/project-review.html)整理第 1～22 課、新電腦驗證與作品集展示計畫，可存成單一 HTML 離線閱讀。
- [第 1～12 課複習手冊：12 課重點、40 題與答案](book/review-01-12.html)。可下載單一 HTML 離線閱讀，閱讀標記與課表勾選分開保存。
- 期間篩選：相同四題與人工向量下，無答案題正確拒答率由 0% 提升至 50%，有答案題 Recall@1 維持 100%。EPS 與營收不符仍未處理。
- 第 13 課已完成：以 LangGraph 建立直線流程（fetch_data → analyze → format_output），並完成「analyze 未回傳 analysis_result 時 format_output 安全降級」的 TDD 練習（中括號 KeyError → .get()）。3 項 graph 測試通過，全套 36 passed、1 xfailed。下一步第 14 課條件路由。
- 第 14 課已完成：Part 1 條件路由（route_after_fetch + add_conditional_edges，空新聞跳過 analyze）；Part 2 工具呼叫與上限（call_tool 節點 + route_after_analyze/route_after_tool + call_tool self-loop 重試循環，max_attempts 節點層 + recursion_limit graph 層安全網）。三條路徑達標，另加工具成功與 recursion_limit 安全網測試。7 項 graph 測試通過，全套 40 passed、1 xfailed。下一步第 15 課人工審核與恢復。
- 以下原始統計與勾選保留早期紀錄，未全面重新驗證；不作為最新接續位置或完整產品交付聲明。最新詳細紀錄請見 [CHECKPOINT.md](CHECKPOINT.md)。

## 課程目標與統計

以現有的 `fin-signal-service` 為起點，完成一個能展示、能評估、能部署的金融 AI 應用。先建立 AI 應用工程能力，再選擇模型微調或金融回測作為延伸。

規劃為 **12 週、24 課**，每週約 2 課，依理解程度與可用時間調整。

| 階段 | 預估時間 | 課數 | 已完成 |
| --- | --- | --- | --- |
| Python 與服務測試基礎 | 第 1～2 週 | 4 | 1 |
| 模型 API 與結構化輸出 | 第 3～4 週 | 4 | 0 |
| 財報 RAG 與品質評估 | 第 5～6 週 | 4 | 0 |
| LangGraph 與流程追蹤 | 第 7～8 週 | 4 | 0 |
| 延伸專題：微調或回測擇一 | 第 9～10 週 | 4 | 0 |
| 部署、作品集與面試 | 第 11～12 週 | 4 | 0 |
| **合計** | **12 週** | **24** | **1** |

- 已完成：**1 / 24 課，約 4.2%**。
- 尚未完成：**23 課**，包含已介紹但尚待練習的內容。
- 下一堂：**第 2 課，Python 環境與專案設定**。簡短確認已介紹的概念後，接第 3 課讀懂測試。

## 勾選規則

- `[x]`：有實作結果，符合該課完成條件。
- `[ ]`：尚未完成；只介紹過概念的內容先不勾選。
- 每堂結束後，同步更新勾選、統計與學習紀錄。
- pytest 的「4 個測試通過」是一次練習成果，不代表完成 4 課。

## 課程 Checklist

### 第一階段：Python 與服務測試基礎（第 1～2 週）

- [x] **第 1 課：執行自動化測試**。使用 pytest 執行現有測試，認識單元測試與 API 整合測試。完成條件：四項測試通過並保留結果。使用者已提供 `4 passed in 1.75s`。
- [ ] **第 2 課：Python 環境與專案設定**。整理 `python3`、pip、虛擬環境、`pyproject.toml`、`-e ".[dev]"` 的關係。完成條件：能說明使用哪個 Python、如何安裝專案，以及開發依賴在哪設定。概念已介紹，待確認理解。
- [ ] **第 3 課：讀懂 Python 與現有測試**。以分析測試介紹 import、函式、型別提示、Enum、assert、async／await。完成條件：能逐行說明 `test_signal_service_domain_logic` 的輸入、呼叫與檢查。
- [ ] **第 4 課：新增測試與 API 驗證**。認識 fixture、Pydantic、GET／POST、HTTP 200／422，練習先寫失敗測試再實作。完成條件：新增看跌新聞案例，並能解釋不合法輸入為何應回傳 422。

### 第二階段：模型 API 與結構化輸出（第 3～4 週）

- [ ] **第 5 課：操作 FastAPI 與接入模型 SDK**。啟動服務、使用 `/docs`，區分 API 層與分析服務層。完成條件：透過 SDK 呼叫模型，從 API 取得分析結果，金鑰不寫入原始碼。
- [ ] **第 6 課：結構化分析結果**。以 schema 定義情緒、事件與理由，理解格式正確和內容正確的差別。完成條件：能解析輸出，並處理拒答、截斷或驗證失敗。
- [ ] **第 7 課：錯誤處理與模型模擬測試**。處理逾時、限流與重試，以 mock 隔離外部模型。完成條件：不呼叫真實模型也能驗證成功及失敗流程，且有重試上限。
- [ ] **第 8 課：新聞分析基準**。準備固定的正面、負面、中性新聞與人工標註。完成條件：比較關鍵字與模型分析的品質，記錄成本、延遲及錯誤案例。

### 第三階段：財報 RAG 與品質評估（第 5～6 週）

- [ ] **第 9 課：財報資料與切塊**。選擇可使用的公開財報，解析 PDF，保留公司、期間與頁碼。完成條件：文字區塊能追溯到原始來源。
- [ ] **第 10 課：Embedding 與基本檢索**。選一個向量儲存方案，建立索引與查詢流程。完成條件：對固定問題找出包含答案的財報段落。
- [ ] **第 11 課：有來源的財報問答**。根據檢索內容回答，加入引用與資料不足處理。完成條件：營收或毛利率回答可核對頁碼，資訊不足時明確表示無法回答。
- [ ] **第 12 課：評估與改善 RAG**。分開評估檢索與回答品質，有需要再加入混合檢索或 rerank。完成條件：用固定題目比較改善前後結果，保留失敗分析。

### 第四階段：LangGraph 與流程追蹤（第 7～8 週）

- [x] **第 13 課：State、Node 與 Edge**。把已可運作的分析步驟整理成 Graph。完成條件：執行「輸入 → 取得資料 → 分析 → 輸出」，並能說明狀態更新。✅ 已完成：build_analysis_graph 直線流程 + analyze_node 注入 + format_output .get() 安全降級，3 項測試通過。
- [x] **第 14 課：條件路由與工具呼叫**。依資料是否足夠決定下一步，設定循環與工具呼叫上限。完成條件：測試資料足夠、不足及工具失敗三種路徑。✅ 已完成：route_after_fetch/route_after_analyze/route_after_tool 三個條件路由 + call_tool 節點 + self-loop 重試循環 + max_attempts/recursion_limit 雙層上限，7 項測試通過。
- [x] **第 15 課：人工審核與恢復**。學習持久化狀態、暫停與恢復。完成條件：流程能等待人工決定，再從保存的狀態繼續。
- [x] **第 16 課：流程追蹤與評估**。選一種追蹤工具，記錄節點耗時、成本與錯誤。完成條件：能從紀錄找出慢或失敗的步驟，並測試完整 Graph。✅ 已完成：State 內建節點／工具追蹤、人工等待、成本語意與 summarize_graph_run，完整 Graph 摘要測試通過。

LangGraph 已做概念介紹，尚未實作。先做清楚的單一流程，有明確需求才加入多個 Agent。

### 第五階段：延伸專題，兩條路線擇一（第 9～10 週）

本階段共計 4 課，不要求兩條路線都完成。開始前依目標職缺、資料與硬體選擇：

| 路線 | 方向 | 預期產出 |
| --- | --- | --- |
| A：模型微調 | 深入模型與訓練 | 與基準比較過的金融文本分類模型 |
| B：金融回測 | 深入訊號研究 | 有資料時點控制與成本假設的回測報告 |

- [x] **第 17 課：研究問題與資料切分**。A：確認算力、資料授權、標註及訓練／驗證／測試集；B：定義預測目標、新聞發布時間、可交易時間與時間切分。完成條件：寫出可驗證的問題與防止資料洩漏的方法。✅ 已完成核心設計：三分類 LoRA 研究問題、M3／16 GB 與 30 分鐘限制、授權閘門、事件分組及時間切分；正式資料集仍須通過授權與品質驗收。
- [ ] **第 18 課：基準實驗**。A：學習必要的 PyTorch 操作，評估簡單分類器或現成模型；B：建立價格策略基準，納入手續費與滑價。完成條件：產出可重現的基準數據。
- [ ] **第 19 課：延伸實驗**。A：依任務選擇分類模型微調或 LoRA，記錄設定；B：加入新聞訊號，控制未來資訊與樣本選擇偏誤，記錄模型可能已接觸歷史結果的限制。完成條件：在相同評估規則下比較基準。
- [ ] **第 20 課：結果與限制**。A：報告分類指標、推論延遲與資源用量；B：報告樣本外績效、回撤、換手與成本敏感度。完成條件：說明有效與無效的情況，不預設微調或新聞訊號一定改善結果。

DPO、MoE、蒸餾、模型量化與高吞吐推論部署列為後續選修，不計入這 24 課。工具依硬體與需求選擇。模型量化和金融量化是不同概念。

### 第六階段：部署、作品集與面試（第 11～12 週）

- [ ] **第 21 課：Docker 與可重現啟動**。整理設定、依賴與啟動方式。完成條件：依文件啟動服務並通過健康檢查，妥善管理金鑰與模型權重。需要時可提前學這課。
- [ ] **第 22 課：CI 與版本紀錄**。用 GitHub Actions 執行檢查，記錄模型、提示詞、資料與實驗版本。完成條件：變更能觸發測試，測試失敗時 CI 會失敗。這些措施不等同已符合金融合規。
- [ ] **第 23 課：作品集與展示**。補齊 README、SPEC、架構圖、評估結果、限制與執行步驟。完成條件：他人能依文件重現主要流程，看懂設計選擇。
- [ ] **第 24 課：履歷與模擬面試**。準備系統設計、測試、RAG 評估與延伸實驗的說明。完成條件：能展示專案，說清楚自己的貢獻、技術取捨與未解問題。

## 目前專案狀態

- 已確認：使用者以 macOS、Python 3.13.16、pytest 9.2.0 執行現有測試，結果為 `4 passed in 1.75s`。
- 現有四項測試：健康檢查、分析核心邏輯、分析 API 成功回應、輸入驗證錯誤。
- 現有 `src/fin_signal/service.py` 以關鍵字判斷情緒與事件，尚未接入外部 AI 模型。
- 新聞抓取、模型串接、財報 RAG、LangGraph 與微調目前均未確認完成。
- 已介紹：TOML 與 Flutter `pubspec.yaml` 的角色對照、自動化測試用途、LangGraph 基本概念。

## 常用指令

進入專案並執行測試，這是使用者已成功執行的方式：

```bash
cd /Users/ted.hsu/Documents/GitHub/ai_studio/fin-signal-service
python3 -m pytest tests/test_signal.py -v
```

若選擇在此資料夾建立虛擬環境，首次設定：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

之後只需啟用既有環境，不必每次重建。是否使用虛擬環境由實際環境決定，不影響第 1 課已完成的紀錄。

## 第一章互動教材

[開啟第一章：可靠的起點](book/chapter-01.html)

完整涵蓋前四課，從十年以上 Android、PHP 與 MySQL 工程經驗切入，包含專案程式碼解說、兩個互動實驗、12 題即時檢核與實作練習。

- Android 對照：JUnit、參數化測試、Kotlin 協程、資源管理與介面契約。
- PHP 對照：Composer、請求驗證、DTO、路由與業務服務。
- MySQL 對照：資料約束、輸入邊界、連線生命週期與阻塞操作。
- 閱讀功能：字體與字級、三種底色、書籤、測驗回饋、閱讀備份與列印。
- 下載完整 HTML 可離線閱讀；互動需要使用支援 JavaScript 的瀏覽器開啟。線上網站尚無離線快取。

教材內的閱讀標記不會自動修改這份課表的實作完成狀態。互動實驗使用 JavaScript 重現指定流程，不是在瀏覽器執行 Python 或呼叫 AI。

## 第二課：課堂複習問答

記錄日期：2026-11-20。共 2 題，整理自實際課堂提問與回答。複習時先自己回答，再核對參考答案。

### 問題 1：部署時還需要開發工具嗎？

**課堂問題：** 如果把專案部署到伺服器，只提供 API，不在上面跑測試或檢查程式碼，pytest 和 Ruff 通常還需要安裝嗎？

**你的回答：**「不用吧」

**回饋：** 正確。只提供 API 時，通常不需要 pytest 和 Ruff；這些工具可放在開發環境或 CI 使用。

**參考答案：** 依目前專案，FastAPI、Uvicorn、Pydantic 屬於服務運作需要的依賴；pytest、pytest-asyncio、HTTPX、Ruff 則被放在額外的 dev 群組。正式環境通常只安裝所需的執行依賴。HTTPX 在其他專案也可能用於正式服務，應依實際用途分類。

**容易混淆：** dev 是專案自訂的額外依賴群組名稱，不是 Python 禁止在正式環境安裝的套件類型。不選 dev，也不會自動移除環境裡既有的開發工具。

### 問題 2：這行安裝指令做了什麼？

```bash
python3 -m pip install -e ".[dev]"
```

**課堂問題：** 請用自己的話說明這行指令：安裝哪個專案、dev 是什麼、-e 有什麼用途？

**你的回答：**「主要是使用 pip 的工具去安裝 [dev] 裡面的依賴」

**回饋：** 正確說出 dev 的用途，再補上「目前專案」與「可編輯模式」就完整了。補充說明後，你表示已了解。

| 部分 | 意思 |
| --- | --- |
| `python3 -m pip` | 使用這個 Python 環境裡的 pip |
| `install` | 執行安裝 |
| `.` | 安裝目前資料夾的專案，以及基本 dependencies |
| `[dev]` | 額外安裝專案定義的 dev 群組依賴 |
| `-e` | 使用可編輯模式，修改一般 Python 原始碼後通常不必重新安裝 |

**完整參考答案：** 使用這個 Python 的 pip，以可編輯模式安裝目前專案，並一起安裝基本依賴和 dev 群組的開發工具。

**容易混淆：** 這行不只是安裝 dev。若修改依賴或部分套件設定，仍可能需要重新執行安裝。引號可避免 shell 將方括號當成檔名比對符號。

## 學習紀錄

| 紀錄日期 | 內容 | 結果 |
| --- | --- | --- |
| 2026-12-10 | 第 14 課實作：條件路由（route_after_fetch + add_conditional_edges）＋工具呼叫（call_tool 節點 + self-loop 重試循環 + max_attempts/recursion_limit 雙層上限） | 7 項 graph 測試通過；全套 40 passed、1 xfailed；Ruff 通過。三條路徑達標，第 14 課標記完成，進入第 15 課 |
| 2026-12-10 | 第 13 課實作：LangGraph 直線流程 State/Node/Edge；加深「key 不存在 vs 值為 None」→ format_output 改 .get() 安全降級 | 3 項 graph 測試通過；全套 36 passed、1 xfailed；Ruff 通過。第 13 課標記完成，進入第 14 課 |
| 2026-11-27 | 第 12 課概念：Recall／Precision、Top-K 取捨、Rerank、Hybrid Search 與 RRF | 已存問答與待複習處；RRF 檢核尚未作答，未實作或執行測試，第 12 課未標記完成 |
| 2026-11-23 | 複習結構化輸出、Pydantic 必填與空值、原文證據與人工評估；開始第 7 課錯誤處理及 Mock | 證據驗證程式與案例已存檔，13 項測試通過；重試邏輯尚待實作，詳見 CHECKPOINT.md |
| 2026-11-20 | 建立第一章四課的互動書籍，從 Android／PHP／MySQL 經驗對照 | 教材完成；實作進度仍由練習結果確認 |
| 2026-11-20 | 記錄第二課兩題課堂問答，包含原回答與補充說明 | 新增可複習紀錄；課程勾選維持由實作完成條件確認 |
| 2026-11-19 | 說明 pytest、虛擬環境、pip 參數、TOML 與 YAML | 概念已介紹，理解程度待練習確認 |
| 2026-11-19 | 使用者提供完整 pytest 結果 | 四項測試通過，第 1 課完成 |
| 2026-11-19 | 說明測試用途、LangGraph 與原課表調整 | 保留概念紀錄，未標記實作完成 |
| 2026-11-19 | 建立 12 週、24 課 Checklist | 完成 1 課，尚未完成 23 課 |

上述日期為本次整理紀錄日期。後續每堂結束，記下執行結果、卡住的地方與下一步，再更新勾選和統計。
