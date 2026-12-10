# 學習進度存檔與交接紀錄 (Checkpoint)

## 最新存檔：2026-12-10（Asia/Taipei）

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
