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
