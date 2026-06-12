# CW2026 PQC 驗證 Server

類 CAVP 的本地化 PQC 驗證平台：對第三方實作（SUT）驗證 ML-KEM (FIPS 203)、ML-DSA (FIPS 204)、SLH-DSA (FIPS 205) 的標準一致性與防錯韌性。

這是**測試編排／檢測 Server**，不是密碼運算 Server——密碼正確性由 oracle（`py-acvp-pqc`）保證，向量來源錨定官方 [`usnistgov/ACVP-Server`](https://github.com/usnistgov/ACVP-Server)。完整定位、架構不變量與紅線見 [`CLAUDE.md`](./CLAUDE.md)。

## 狀態

**Phase 1 完成（2026-06-12）**

| Phase | 交付物 | 說明 |
|---|---|---|
| 0 | Oracle wrapper | `src/cavp/mlkem_oracle.py`；封裝 `py-acvp-pqc`，支援確定性種子注入 |
| 0 | liboqs 交叉驗證 | ML-KEM-512/768/1024 全通過；確認 oracle 可信 |
| 0 | KAT 向量釘版 | 180 cases（75 keyGen + 75 encaps + 30 decaps）；溯源至 ACVP-Server `15c0f3de` |
| 0 | 抽象資料模型 | `KATTestCase` / `SUTResponse` / `TestVerdict` / `SUTDriver` Protocol / `compare()` |
| 1 | KAT pipeline | `run_kat(driver, cases) → PipelineResult`；純同步 orchestrator |
| 1 | 指定接口 adapter | `ACVPJsonSUTDriver`：KATTestCase ↔ ACVP-style JSON dict，第一個 SUT adapter |
| 1 | 判卷正確性自測 | known-good（全 PASS）+ known-broken（BIT_FLIP / RETURN_ERROR）假 SUT 自測 |

下一步：Phase 2——錯誤注入引擎 + 隱式拒絕判讀（先寫「期望行為矩陣」規格再實作）。

## 快速開始

```bash
git clone --recurse-submodules <repo>
cd CAVP-FIPS203
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q          # 18 passed
```

## 目錄結構

```
src/cavp/
├── mlkem_oracle.py     # oracle wrapper（唯一真值來源）
├── oracle_types.py     # oracle I/O 資料類別
├── models.py           # 抽象 request/result 模型（含 compare()）
├── kat_loader.py       # 讀取 vectors/pinned/ → KATTestCase
├── kat_runner.py       # run_kat() + PipelineResult
└── adapters/
    └── acvp_json_sut.py  # 指定接口 adapter（ACVP-style JSON）

vectors/pinned/
├── mlkem_keygen.json   # ML-KEM KeyGen KAT 向量
├── mlkem_encdec.json   # ML-KEM Encaps/Decaps KAT 向量
└── vectors.lock        # 溯源記錄（ACVP-Server commit + SHA-256）

vendor/
├── py-acvp-pqc/        # oracle（submodule）
└── acvp-server/        # 官方向量來源（sparse submodule）

tests/
├── test_oracle_crossval.py  # oracle × liboqs 交叉驗證
├── test_kat_loader.py       # KAT loader smoke tests
├── test_kat_pipeline.py     # KAT pipeline end-to-end 自測
├── fake_suts.py             # known-good / known-broken 假 SUT 工廠
└── selftest_kat.py          # 釘版向量快速自測
```

## 開發

- 開發守則與紅線：見 [`CLAUDE.md`](./CLAUDE.md)
- 治理 hooks：見 [`.claude/hooks/`](./.claude/hooks/)
- 技術棧：Python 3.12+ · FastAPI · RQ · oracle=`py-acvp-pqc` · 交叉驗證=`liboqs 0.15.0` · 沙箱=`nsjail + seccomp`
- Lint／格式：`ruff check src/ tests/ scripts/`
- 型別：`mypy src/ tests/`
