# 第二階段練習：目標價與原文證據

本練習接續已跑通的 Gemini 結構化輸出。學習重點：**格式驗證通過，不代表內容符合原文。**

## 程式流程

1. `schemas.py` 定義 `target_price_evidence`，未提及目標價時與 `target_price` 一起回傳 `null`。
2. `test_gemini.py` 的 Prompt 要求只抽取原文明確提及的目標價，附上逐字引文。
3. `evidence.py` 檢查欄位配對、引文是否存在於標題或內文，以及明確目標價數字是否一致；失敗時拋出 `ValueError`，不默默接受結果。
4. `target_price_cases.json` 保留人工預期答案：有目標價為 `1400.0`，只有營收、目前股價或未證實傳聞為 `null`。

證據檢查只支援明確的中文「目標價」或英文 `target price` 與阿拉伯數字報價。它不能完整判斷否定句、公司歸屬、幣別、多個目標價或金額單位；這些需要擴充資料與人工核對。模型漏掉目標價而回傳兩個 `null`，也要靠人工標註案例才能發現。

## 本機測試，不呼叫模型

在 `fin-signal-service` 資料夾，使用已安裝專案及開發依賴的 Python：

```bash
python3 -m pytest tests -q
```

測試使用人工建立的模型回應，確認可接受正常資料、拒絕捏造引文、營收或股價冒充目標價，以及金額不一致。**這些測試通過並不表示 Gemini 已答對這些新聞。**

## 真實模型評估

確認環境已安裝 `google-genai` 且已設定 `GEMINI_API_KEY` 後執行：

```bash
python3 test_gemini.py
```

這會針對目前四筆案例呼叫 Gemini，可能產生費用。程式逐筆顯示預期值、實際值與原文證據；任一案例失敗時以非零狀態結束。不要把金鑰寫入檔案或提交到 Git。

目前這是獨立的手動評估程式，尚未把 Gemini 接入 FastAPI。原有關鍵字服務也會回傳它抽取到的原文字串作為證據。

複習題：為何「營收 1400 億元」不能用來支持 `target_price=1400.0`？引文存在於新聞中，還有哪些情況可能判斷錯誤？

## 第 12 課：離線 RAG 評估

`rag_cases.json` 使用虛構甲公司財報、人工標準證據及手工向量，包含毛利率、營收、缺少 EPS、年份不符四題。它用來驗證評估流程與展示失敗原因，不能代表真實 Embedding 或模型品質。

在 `fin-signal-service` 目錄執行（不需 API 金鑰）：

```bash
PYTHONPATH=src python3 -m fin_signal.rag_evaluation --cases examples/rag_cases.json --top-k 1 --threshold 0.6
PYTHONPATH=src python3 -m fin_signal.rag_evaluation --cases examples/rag_cases.json --top-k 1 --threshold 0.8
```

本案例的結果：

| 門檻 | 有答案題平均 Recall@1 | 無答案題正確拒答率 | 有答案題錯誤拒答率 |
| --- | --- | --- | --- |
| 0.6 | 100% | 0% | 0% |
| 0.8 | 100% | 0% | 50% |

分析：毛利率題找到正確 A，分數為 0.75，提高門檻導致誤拒答。缺少 EPS 與年份不符的兩題卻都取得 1.0 的人工相似度，因此兩個門檻都無法使它們正確拒答。這揭露現有服務只看向量、不核對問題期間或指標的限制；提高門檻未必能解決。

Recall 與 Precision 在門檻篩選前計算，摘要僅平均有答案題；無答案題的 Recall 為 `null`，另計正確拒答率。Precision@K 固定除以 K，即使候選不足 K；與先前課堂「取回筆數恰等於 K」的例子一致。若某類題目不存在，該類摘要回傳 `null`，不當成 0%。本程式尚未評分回答內容正確性或引用是否完整支持答案。

下一步：先閱讀逐題結果，解釋兩種失敗（門檻擋掉正確資料、資料不支持問題卻被接受），再討論期間／指標核對與真實檢索改善。Hybrid Search、RRF、Rerank 尚未實作。


## 已知缺口：未證實的目標價傳聞

新增案例「市場傳聞台積電目標價 1500 元，券商尚未證實。」人工預期是 `target_price=null`、證據為 `null`，因為本練習要求已確認來源的分析師目標價。

若模型錯誤回傳 1500 並引用整句，現有驗證仍會接受：文字與金額核對無法判斷傳聞是否證實。`test_rejects_unconfirmed_target_price_rumor` 保留「應拋出 ValueError」的目標行為，並以嚴格 `xfail` 記錄目前缺口。這不是修復完成；未來修復後測試會變成 XPASS 並使測試失敗，提醒移除標記。

本次證據測試結果：10 passed、1 xfailed；未呼叫真實模型。下一步先討論如何核對來源與否定語意，再決定驗證策略，避免只加關鍵字就誤擋已澄清且保留有效目標價的新聞。


## 目標價彙整練習：去重、更新與平均

`src/fin_signal/target_price_summary.py` 為獨立教學模組，輸入是呼叫端已確認有效的 `VerifiedQuote`，不負責新聞抽取、語意驗證或人工審核，也尚未接入 API。來源、原文與審核歷史仍須由上游保存；此模組不修改輸入，也不提供持久化功能。

- 同一版本的報告用同一 `report_id`，媒體轉載不重複計數；修正版必須使用不同 ID。
- 同一證券與幣別，每家券商採用截至 `as_of` 的最新版本；時間須含時區，再檢查是否落在最近 30 天的含端點視窗內。
- 券商、報告與證券識別需由上游統一，不能以新聞網址直接充當報告 ID。
- 同 ID 資料衝突，或同券商最新版本時間相同卻有不同 ID，拋出錯誤要求確認，不任意挑選。
- 不換匯、不進行 ADR 股份換算；不同證券或幣別不納入。均值用 Decimal 計算，沒有可用資料時回傳 None，不回傳 0。
- 本練習假設修正版以較晚時間表示更新；不處理撤回、跨幣別版本更替或複雜報告繼承關係。

核心案例：乙證券上午 1400、下午修正 1350；丙證券 1250 被三家媒體轉載。測試先檢查選中 yi-v2 與 bing-v1 兩份報告，再檢查平均為 1300。

```bash
python3 -m pytest tests/test_target_price_summary.py -v
```


## 第 12 課改善比較：明確期間篩選

FinancialVectorStore 與 FinancialRAGService 新增可選 `fiscal_period`，先精確比對區塊期間再計算 Top-K；未指定時保持原有行為。呼叫端須提供如 `2026Q3` 的期間，此次不從自然語言解析或猜測。

在 fin-signal-service 目錄重現相同四題的比較：

```bash
PYTHONPATH=src python3 -m fin_signal.rag_evaluation --cases examples/rag_cases.json --top-k 1 --threshold 0.6
PYTHONPATH=src python3 -m fin_signal.rag_evaluation --cases examples/rag_cases.json --top-k 1 --threshold 0.6 --filter-period
```

完整逐題輸出保存於 `rag_period_comparison.json`。兩次只切換期間篩選，題目、人工向量、K 與門檻一致。

| 指標 | 改善前 | 改善後 |
| --- | --- | --- |
| 有答案題平均 Recall@1 | 100% | 100% |
| 無答案題正確拒答率 | 0/2（0%） | 1/2（50%） |
| 有答案題錯誤拒答率 | 0/2（0%） | 0/2（0%） |

2026Q3 題不再引用 2025Q3 段落，改為無結果拒答；2025Q3 毛利率、營收題仍找到 A、B。缺少 EPS 題仍錯用同期間營收，因期間篩選不檢查財務指標，這是保留的失敗案例。

限制：四題與人工向量只能驗證本例的流程效果，無法代表真實財報問答品質；此次沒有新增指標核對、公司篩選、真實 Embedding、Hybrid Search 或 Rerank。


## 第 15 課 SQLite 人工審核

在 fin-signal-service 目錄啟用虛擬環境並安裝 `python -m pip install -e ".[dev]"` 後執行。

```bash
python examples/review_sqlite.py start --db /tmp/fin-reviews.sqlite --thread-id review-001
python examples/review_sqlite.py approve --db /tmp/fin-reviews.sqlite --thread-id review-001
```

兩個指令各自啟動獨立 Python 程序。第一個指令分析並保存待審狀態後結束，第二個從相同資料庫與 thread_id 恢復，核准後輸出報告。駁回時將 `approve` 改為 `reject`。每件新案件使用新的 thread_id，已存在的案件會拒絕再次 start。

使用 AsyncSqliteSaver 搭配現有非同步 Graph，連線在 async with 結束時關閉。此範例使用模擬新聞與規則分析。pytest 以暫存資料庫驗證跨程序恢復、案件隔離及核准／駁回，恢復時保留原分析且不重抓新聞。


## 第 17 課標籤人工抽查

以下指令從 Hugging Face rows API 讀取 Alpha Vantage Financial Sentiment News 的隨機資料頁，建立 100 筆分層審核檔。

```bash
PYTHONPATH=src python examples/create_label_audit.py
```

輸出為 `data/audits/alpha_label_audit.csv`，包含來源 split、row index、新聞、時間、原始標籤、人工標籤、是否一致與爭議原因。類別固定為 bearish 34、bullish 33、neutral 33；`--seed` 可控制可重現抽樣。

`data/audits/` 已加入 Git 忽略，審核新聞不會進入版本庫。資料卡授權及原始新聞權利仍待核對，本檔只供本機研究審核。


## 第 22 課實驗版本紀錄

`experiment_record.template.json` 保存程式、模型、資料、提示詞、LoRA 設定、執行環境、指標與限制。開始實驗時複製一份並填入實際 revision；尚未執行的指標維持 `null`，不可填入預期值。

GitHub Actions 的 `.github/workflows/ci.yml` 會在 push、Pull Request 或手動觸發時，以 Python 3.11 與 3.13 執行 Ruff 和 pytest。測試使用 Mock，不需要 Gemini API 金鑰。


## PyTorch 核心補課

先安裝獨立 ML 依賴，再執行小型三分類範例：

```bash
python -m pip install -e ".[dev,ml]"
PYTHONPATH=src python examples/pytorch_sentiment_basics.py
```

範例涵蓋 TensorDataset／DataLoader、nn.Module、Linear、CrossEntropyLoss、backward、Adam、train／eval、no_grad，以及 checkpoint 保存與載入。教學資料刻意設計成容易分離，100% 驗證正確率只用來確認流程運作，不代表真實金融新聞品質。
