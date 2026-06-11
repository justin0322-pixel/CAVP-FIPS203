# CLAUDE.md — CW2026 PQC 驗證 Server

> Claude Code 每個 session 都會讀這份。內容是專案定位、架構不變量、紅線與慣例。
> 紅線同時由 `.claude/hooks/` 的 PreToolUse hook 強制執行（軟提醒 + 硬攔截雙層）。

## 專案定位

本專案是一套 **測試編排／檢測 Server（orchestration server），不是密碼運算 Server**。

平台本身**不計算** PQC 的正確答案；密碼運算發生在兩端——受測實作（SUT，第三方提交）與當作標準答案的 oracle。Server 的職責是：發題、驅動 SUT、與 oracle 比對、注入錯誤、判讀、出報告。角色定位接近 ACVP 的 client-server 協定——**本平台是「判卷的伺服器端」**。

- **範圍**：ML-KEM（FIPS 203）、ML-DSA（FIPS 204）、SLH-DSA（FIPS 205）。
- **技術棧**：Python · FastAPI · RQ · oracle=`py-acvp-pqc` · 交叉驗證=`liboqs 0.15.0` · 沙箱=`nsjail + seccomp`。
- **向量／介面格式**：採 ACVP-style JSON。

## 架構不變量

- **核心測試引擎必須維持 interface-agnostic**：orchestrator／comparator 只認**抽象的 request／result**，**絕不可**把特定傳輸方式（HTTP、subprocess）寫死進核心邏輯。
- 三種提交方式各為一個 **adapter**，置於 `SUT Driver` 抽象介面之後：executable（沙箱內二進位，stdio／檔案 I/O）、API（HTTP／gRPC client）、指定接口（ACVP-style JSON）。
- 三種提交方式**都必須**提供「確定性模式」入口，接受注入的隨機性（KeyGen 的 `d, z`；Encaps 的 `m`）。否則無法做 KAT。

## 紅線（絕對不可違反；亦由 hook 強制）

1. **Oracle 完整性**：`py-acvp-pqc` 是唯一真值來源。**絕不**重寫、修改、優化或「修正」oracle、或任何地方的密碼運算。平台永遠不自行計算密碼答案。`oracle/` 目錄唯讀。
2. **ML-KEM 隱式拒絕**：結構合法但被竄改的密文，Decaps **必須回確定性偽隨機金鑰，不是錯誤**。**絕不**把程式「修正」成對竄改密文丟 exception。錯誤注入分類規則：
   - 結構性非法輸入（長度／編碼錯）→ 預期**明確報錯**。
   - 合法但被竄改的密文 → 預期**隱式拒絕（偽隨機金鑰）= PASS**，不是 FAIL。
3. **向量版本釘選**：KAT 向量由釘版 oracle 生成、以 `liboqs` 交叉驗證、釘版並記 hash。**絕不**讓模型自行生成「預期輸出」；**絕不**在釘版程序外重生或更動向量。
4. **沙箱強制**：SUT 二進位在 `nsjail + seccomp` 下執行——禁網路、限檔案系統、限資源、逾時。**絕不**為了「讓測試過」而放寬沙箱設定。
5. **核心 interface-agnostic**（見上，作為硬性編碼規則在此重申）。

## 開發慣例

- Python 3.12+；lint／格式用 `ruff`，型別用 `mypy`，測試用 `pytest`。
- 每次改動由 **PostToolUse hook** 自動跑 `ruff` + `mypy`；動到一致性／比對／錯誤注入的程式時，自動跑 **KAT 自測**（known-good + known-broken reference SUT，確認判卷邏輯本身仍正確）。
- 提交前所有測試需綠燈。
- **不要動**：`oracle/`、`vectors/pinned/`、`sandbox/`（亦由 hook 攔截）。

## 代理人工作守則

- 動到任何紅線相關區域前，先進 **plan mode**、由人審過再執行。
- 對密碼正確性有疑問時，**停下來問**或開「spec 對照 subagent」核對 FIPS 原文，不要用猜的。
- 探索／查找用 **subagent**，主線只留決策與實作。
