# YONC 背景派工與待驗收流程

> **規劃與實作範圍：**本頁前半記錄期望流程，不代表每項介面或主動提醒已實現。
> 第一版的已知範圍與後續項目列於文末，操作入口見 [Live Work 說明](../operations/live-work-loop.md)。
> 目前 UuMA 程式以 Graph 節點和 assignment 狀態投影出 `WAITING_ASYNC`、
> `REVIEW_NEEDED` 等畫面狀態；不要把這些名稱直接當作 Graph 資料庫狀態。
> 實際行為與部署版本分別查 [LiveWorkLoop](../../src/uuma/live_work.py) 和執行服務。

原始流程紀錄 · 2026 年 12 月 1 日

當使用者問「我現在應該做什麼？」，Live Agent 從 Project Graph 找到符合當前情境、可推進的 Action。這可以是 L5 Nano-Action，也可以是可直接執行的葉節點 L4。一條工作線需要等待時，使用者可以先做另一條線的事。原線收到結果後，使用者可以選擇何時回去驗收。

## 從派工到驗收

1. **先釐清 Scope。** 每個 Action 依 Scope Doc 執行。範圍不清楚時，Live Agent 進入 Discussion Mode，逐項確認需求、限制、預期產物與驗收條件，再把確認的內容寫回 Doc。
2. **派工後切線。** Live Agent 將確認的 Scope 交給背景 AI Worker，線 A 進入 `WAITING_ASYNC`。Agent 隨即提出線 B、線 C 或另一個專案的下一個 `READY` Action。使用者可以繼續工作，也可以先結束通話。
3. **交付進入待驗收。** Worker 回送結果後，原 Action 進入 `REVIEW_NEEDED`。待驗收項目保留對應的專案、工作線、Action、Scope Doc 與該次交付。通話關閉時也能累積交付，下次進入語音或手動介面可以接著查看。
4. **在自然停頓時回切。** Live Agent 等使用者說完或做完目前一步，再提示「線 A 的成果回來了。你要現在驗收，還是做完線 B 這一步再回去？」選擇稍後時，交付留在待驗收清單，當前焦點留在線 B。
5. **驗收並記錄。** 使用者依 Scope Doc 的條件檢查該次交付，將驗收決定與結果記回對應的 Doc／Action。接受後，Action 才進入 `DONE`，並可接續下一步。需要補做時，回饋跟著該次交付保留，Action 繼續處理。

列印、下載等實體等待使用 `WAITING_PHYSICAL`，同樣可以先切換工作線。時間到時，Agent 提示使用者回去檢查。使用者確認實際結果後，再記錄完成或繼續等待。

## 待驗收清單或看板

同一份 Project Graph 狀態可以呈現為「待驗收」清單，也可以用看板顯示 **執行中 → 等待中 → 待驗收 → 已完成**。以清單呈現時，每列可顯示一筆交付的專案／工作線、Action 名稱、Scope Doc、結果摘要與驗收入口。以看板呈現時，`REVIEW_NEEDED` 就是「待驗收」欄。這兩種呈現也可以並存，實際版型可隨介面設計決定。

純語音時，Live Agent 讀出同一份待驗收項目。在螢幕加語音模式，可先從畫面選擇要看的項目。關閉 Agent 時，待驗收項目仍可由手動介面查看。

## 第一版的對應

目前第一版沿用 YONC 的葉節點 L4 Action 與 Daily 焦點。UuMA 背景交付可同步到 YONC，並透過下一個語音回合查詢或以人工審核指令記錄決定。待驗收畫面與自然停頓時的主動提醒是後續介面目標。 [Live Work 操作說明](../operations/live-work-loop.md) · [YONC 派工與驗收契約](../yonc-action-assignments.md)
