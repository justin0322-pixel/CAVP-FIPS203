# CW2026 PQC 驗證 Server

類 CAVP 的本地化 PQC 驗證平台：對第三方實作（SUT）驗證 ML-KEM (FIPS 203)、ML-DSA (FIPS 204)、SLH-DSA (FIPS 205) 的標準一致性與防錯韌性。

這是**測試編排／檢測 Server**，不是密碼運算 Server——密碼正確性由 oracle（`py-acvp-pqc`）保證。完整定位、架構不變量與紅線見 [`CLAUDE.md`](./CLAUDE.md)。

## 狀態

Phase 0（地基建置中）。

## 開發

- 開發守則與紅線：見 `CLAUDE.md`
- 治理 hooks 與安裝說明：見 `.claude/hooks/README.md`
- 技術棧：Python · FastAPI · RQ · oracle=`py-acvp-pqc` · 交叉驗證=`liboqs` · 沙箱=`nsjail + seccomp`

setup verified
