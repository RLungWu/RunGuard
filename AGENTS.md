# RunGuard：專案管理與 Agent 工作指南

適用於整個 repository。最近盤點：2026-12-24。

本文件提供開發入口、目前進度與必須遵守的契約。詳細設計與歷史決策留在
milestone 規格及 ADR；功能或進度改變時，請同步更新本文件。

## 1. 專案定位與當前焦點

RunGuard 比較機器學習實驗的 baseline 與 candidate：一行指令回答「這次改動能不能信」，
輸出 PASS／WARN／FAIL 與一句理由。證據不足時必須明說，不能給 PASS。

流程：資料載入 → canonical model → seed 配對 → config 差異檢查 → 統計證據 → policy
→ Pass / Warn / Fail。

**目前焦點：`v0.2.0`（判定改用 paired t 區間）。** 之後等待用在真實實驗。決策見
[trade-off 紀錄](docs/architecture/tradeoffs-and-tech-choices.md)；標示「待決」的事項由負責人拍板，不要自行實作。原 M4–M10 已由精簡計畫取代（見 `ROADMAP.md`）。
先用在真實論文實驗，確認有用才考慮新功能；W&B 已延後（D14）。
**不做**：MLflow、HTML 報告、儀表板、LLM 解說、自動找原因。

| 階段 | 已有能力 | 邊界與剩餘工作 |
| --- | --- | --- |
| M0 基礎設施 | Python package、CLI、pytest、Ruff、mypy、pre-commit、GitHub Actions CI | 早期的 `minimal.py` 已於 `v0.1.1` 移除 |
| M1 Canonical model | Pydantic v2 strict models、三種本機 JSON 格式、驗證與 round-trip 測試；changelog 有 `0.0.2` 條目 | 不包含遠端來源、schema migration 或 artifact storage |
| M2 本機配對比較 | seed 配對、metric direction、平均、中位數、positive-pair rate、run provenance；changelog 有 `0.0.3` 條目 | M2 交付時只讀 summary、文字輸出；M3 已擴充選值與 evidence 輸出 |
| M3 統計證據 | bootstrap、paired `d_z`、positive-pair、mean-vs-median、leave-one-pair-out、summary／final／best 選值、multi-metric 與 config 差異 evidence | `v0.0.4` 從未打 tag，PR 32 也未合併到 `main`；隨 `v0.1.0` 一起發布 |
| v0.1 判定 | `policies/`、TOML policy、exit code、`--allow-config-diff`、`examples/digits` | 一次只比一個 metric；只讀本機 JSON |

## 2. 開工與交付流程

1. 查看 `git status`，保留既有未提交變更。
2. 閱讀本次工作對應的 milestone、ADR、程式與測試，確認範圍及驗收條件。
3. 聚焦當前 milestone；超出 non-goals 的構想記入後續規劃。
4. 依下方模組邊界與資料契約實作，執行適當檢查。
5. 同步相關規格、進度與 release notes，回報變更、實際驗證和剩餘限制。

非瑣碎工作依 milestone → issue → branch → PR → tests → release notes 追溯。
Agent 新建分支預設使用 `codex/<change>`；commit 採 Conventional Commits，
例如 `feat(statistics): ...` 或 `docs: ...`。完整協作規則見 `CONTRIBUTING.md`。

高成本或跨模組的設計決策記錄於 ADR；局部且容易反轉的選擇不必新增 ADR。
`main` 必須保持可安裝並通過必要檢查。里程碑完成與發布須滿足對應 release gate，
不能只因 planned issues 已做完就標記完成。

## 3. 文件導航

| 要確認的內容 | 文件 |
| --- | --- |
| v0.1 範圍與驗收 | [v0.1 規格](docs/milestones/v0.1-decision.md) |
| 判定規則 | [ADR-0005](docs/adr/ADR-0005-decision-policy.md) |
| M3 契約、驗收與未決問題 | [M3 規格](docs/milestones/M3-statistical-evidence-engine.md) |
| Canonical model 的設計與回顧 | [M1 規格](docs/milestones/M1-canonical-experiment-model.md) |
| 本機配對比較的交付範圍 | [M2 規格](docs/milestones/M2-local-paired-comparison.md) |
| 待決 trade-off 與已定技術選型 | [Trade-off 紀錄](docs/architecture/tradeoffs-and-tech-choices.md) |
| Summary、方向與 pairing 語意 | [ADR-0004](docs/adr/ADR-0004-comparison-value-semantics.md) |
| 架構與依賴邊界 | [ADR-0001](docs/adr/ADR-0001-modular-monolith.md) |
| Canonical model 的決策理由 | [ADR-0002](docs/adr/ADR-0002-canonical-domain-model.md) |
| 開發及 PR 流程 | [CONTRIBUTING.md](CONTRIBUTING.md) |
| 里程碑管理與長期方向 | [Milestone 管理](docs/milestones/README.md)、[ROADMAP.md](ROADMAP.md) |
| 產品介紹與版本紀錄 | [README.md](README.md)、[CHANGELOG.md](CHANGELOG.md) |

現有能力以程式和測試確認；預期行為依相關 ADR 與詳細 milestone 規格判讀。
遇到衝突應記錄並同步修正，不能將規劃描述當成已實作功能。

## 4. 程式結構與依賴邊界

```text
src/runguard/
  domain/models.py          canonical experiment、run、metric models
  sources/local_json.py     本機 JSON 載入與格式轉換
  comparison/models.py      metric direction、pair、comparison result
  comparison/selection.py   summary／history checkpoint 選值
  comparison/paired.py      canonical seed 配對與比較
  comparison/config.py      paired runs 的描述性 config 差異
  statistics/models.py      bootstrap、effect size 與 evidence models
  statistics/bootstrap.py   percentile bootstrap 實作
  statistics/t_interval.py  paired t 區間（判定使用）
  statistics/effect_size.py paired Cohen's d_z
  statistics/sensitivity.py leave-one-pair-out sensitivity
  statistics/multi_metric.py primary／secondary metric conflict evidence
  statistics/evidence.py    由 ComparisonResult 建立 PairedEvidence
  policies/models.py        Policy、Decision、Verdict
  policies/loading.py       TOML policy 載入
  policies/config_check.py  拒絕未宣告的 config 差異
  policies/evaluate.py      Pass / Warn / Fail 規則
  cli/main.py               argparse 入口與模組組合
  cli/output.py             evidence 的文字與 experimental JSON 輸出
tests/
  unit/                     模組與契約測試
  integration/              compare CLI 端到端測試與 M3 benchmark scenarios
  fixtures/                 有效、無效與合成實驗資料
  fixtures/benchmarks/      十組 seed benchmark fixtures、generator 與設計說明
examples/digits/            公開資料集的多 seed 範例與已提交的 runs
examples/mario/             Mario DQN case study：短訓練結果、圖與文章草稿
benchmarks/                 誤判率模擬、區間方法比較與 PASS 重現率
docs/
  milestones/               詳細範圍、驗收、決策與回顧
  adr/                      架構決策
```

採 modular monolith，一個可安裝的 Python package：

- `domain` 不依賴其他內部模組，也不依賴 tracking SDK 或來源 JSON 格式。
- `sources` 將外部資料轉成 domain objects，分析模組不直接讀取來源格式。
- `comparison` 與 `statistics` 不直接依賴 source adapter、W&B 或 MLflow SDK。
- CLI 負責組合資料來源與分析；計算邏輯留在分析模組。
- 新功能沿 canonical 路徑擴充。
- `policies` 只依賴 domain、comparison、statistics；`statistics` 的 evidence 本身不下結論。
- `findings/` 只有空目錄，遠端 adapters 尚未建立，不能假定相關 API 已存在。

## 5. 已交付能力與資料契約

### M1：Canonical experiment model

`domain/models.py` 使用 Pydantic v2 的 `strict=True, extra="forbid"`，
避免不透明的型別轉換與額外欄位被靜默忽略。

| Model | 責任與驗證 |
| --- | --- |
| `MetricPoint` | 保存 step 與 value；value 可為 `None` |
| `MetricSeries` | 保存 points，拒絕重複 step，依 step 遞增排序 |
| `RunConfig` | 保存 run 設定 |
| `ArtifactReference` | 保存 URI、可選類型與 digest；不下載或驗證 artifact |
| `Run` | 保存 run ID、可選 variant／seed、config、history、summary、artifacts 與 source metadata |
| `ExperimentGroup` | 保存 group ID 與 runs；要求 group 內 run ID 唯一 |

必須保留以下語意：

- Run ID 的唯一性限於同一 group；沒有 seed 的 run 可以保存，但不能參與 seed 配對。
- History 使用 point list，保留 step 語意並能檢查重複值。
- Missing value 明確保留；ingestion 不擅自刪除，下游依明確契約處理。
- Summary 與 history 分開保存，不推定 summary 等於 best 或 final checkpoint。
- 來源特有 metadata 與 artifact 資訊透過對應欄位保留。

`load_local_json()` 由呼叫端明確指定格式，不自動猜測：

| 格式 | 轉換方式 |
| --- | --- |
| `canonical` | 直接驗證 `ExperimentGroup` |
| `nested` | 驗證來源格式，將 history dictionary 轉為 `MetricSeries` |
| `m0` | 驗證 flat scalar metrics，轉為 summary；必須提供 group ID，不虛構 history |

M1 測試涵蓋 serialization、round-trip、missing value、duplicate step 與 duplicate
run ID。Timestamp normalization、public schema compatibility、自動 migration、
artifact storage 與遠端 API 不在已交付範圍。

### M2：本機 canonical paired comparison

`compare_group()` 接收 `ExperimentGroup`、兩個 variant、metric 與 direction，
回傳 `ComparisonResult`。M2 交付時只讀 `Run.summary_metrics[metric]`；M3 起預設仍為
`value_source=summary`，另可明確指定 `history` 加 `final`／`best` checkpoint policy
（見 ADR-0004 Value selection）。各來源間不 fallback，缺值時不可自動改讀其他來源。

| 數值 | 定義 |
| --- | --- |
| `raw_difference` | candidate − baseline |
| `improvement_difference`，higher-is-better | candidate − baseline |
| `improvement_difference`，lower-is-better | baseline − candidate |
| Positive pair | `improvement_difference > 0`；平手不算 |
| Positive-pair rate | positive pair 數 ÷ 有效 paired observations 數 |

每個 pair 保留 seed、兩個 run ID、原始值與兩種 difference，並依 seed 排序。
Aggregate 保留 group、variants、metric、direction、value source，以及 raw／improvement
的平均、中位數、positive pair 數與比例。

以下情況必須以 `ComparisonError` 明確失敗：

- Baseline 與 candidate variant 相同，或 direction 不受支援。
- 選取的 run 缺 seed，或同一 `(variant, seed)` 出現多筆 run。
- 指定 summary metric 不存在，或值為 `None`、NaN 或無限大（final checkpoint 亦同）。
- 兩邊 seed 集合不同，或沒有可配對的 run。

不可默默丟棄 unpaired runs、補零、覆蓋重複資料或改變分母。
`compare_group()` 的 seed 配對不代表已驗證可比較性；CLI 另以 `policies/config_check.py`
拒絕未宣告的 config 差異。Dataset 與 code revision 只有記錄在 config 時才檢查得到。

CLI 支援 `--input-format {m0,nested,canonical}`、`--group-id`、兩個 variant、
metric、`--pair-by seed` 與兩種 direction。文字輸出包含 value source、direction、
pair 數、raw difference 的平均／中位數與 positive-pair rate。M3 起，這些摘要行之後
會附加 evidence（見第 6 節），並新增 `--value-source`、`--checkpoint`、`--random-seed`、
`--confidence-level`、`--resamples` 與 experimental `--format json`。
Checkpoint selection、統計 evidence、incomplete-pair 模式與 release policies 均未包含於 M2。

## 6. 統計證據與判定契約

M3 輸出統計證據及限制，不產生 severity、因果結論或 Pass / Warn / Fail。
下列契約均已實作；判定由 `policies` 負責。

| 能力 | 契約 |
| --- | --- |
| Bootstrap | 對已配對的 direction-aware improvement 抽樣，不獨立抽 baseline／candidate |
| 預設參數 | Mean 的 95% percentile interval、10,000 resamples，明確記錄 random seed；只供參考，不影響判定 |
| Paired t 區間 | Mean 的 95% 雙側區間，判定使用此區間；少於兩個 pair 為 insufficient evidence；全部相同時寬度為零 |
| 樣本不足 | 少於兩個 pair 時，`PairedEvidence` 以 `InsufficientEvidence` 表達；底層 `bootstrap_mean` 仍以 `BootstrapError` 拒絕 |
| Effect size | Paired Cohen's `d_z`，sample standard deviation 使用 `n - 1`；零變異回報 `zero-variance` insufficient evidence |
| Leave-one-pair-out | 只對 mean；保留移除的 seed／run IDs、完整與移除後平均、signed（`loo - full`）／absolute change；最大影響完全平手時取最小 seed |
| Final checkpoint | 選最大 step；末點 missing 必須回報 missing evidence，不改用較早的點 |
| Best checkpoint | 依 direction 選最佳值，忽略 missing，平手選最早 step；無有效值時回報 missing evidence；非有限值無法排序而拒絕 |
| Multi-metric | 由既有 `PairedEvidence` 組合；所有 metric 須同 group、variants 與完全相同的 pairs；`direction_conflict` 只看 mean 正負號相反（0 不算方向）；另附描述性 `opposing_pair_count`；CLI 不暴露 |
| Provenance | 保留輸入 pairs、來源 run IDs、方法參數、value source、checkpoint policy（result 層）／selected step（pair 層）、假設與限制 |

不自動刪除 outlier，也不將 influence 數字直接轉成「被單一 seed 主導」的結論。
主要 benchmark 目標約十組 paired seeds，與 bootstrap resamples 數量分開記錄。

修改 benchmark fixtures 時改 generator 再重新產生。
M3 的 Open Questions 已於 2026-10-30 定案（trade-off 紀錄 D4–D8），開工前先查看
對應條目；新的未決問題記入 trade-off 紀錄，不自行視為已定案。

### 判定契約

依序判斷（improvement 為正代表變好，`max_regression` 是 metric 單位的絕對值）：

1. 平均比 `-max_regression` 更差 → FAIL（seed 不足也會擋，理由會註明）。
2. Pair 數少於 `min_seeds`（預設 10）→ WARN，不可 PASS。
3. Paired t 信賴區間下界高於 `-max_regression` → PASS；下界離門檻不到「平均到下界」
   的 1/4 時，理由註明 narrow pass，判定不變。
4. 其餘 → WARN。

Exit code：PASS／WARN 為 0、FAIL 為 1、輸入無效為 2。修改規則時同步更新 ADR-0005、
README 與 `examples/digits`；`tests/integration/test_digits_example.py` 會檢查文件中的輸出。

## 7. 開發環境與驗證

Python 需求為 `>=3.11`，`.python-version` 與 CI 使用 3.11；runtime dependency
為 Pydantic v2；NumPy／SciPy 只在 dev extra 中作為測試 reference，`src/` 不得 import。優先使用既有 `.venv`；新環境設定如下：

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

本機 smoke example：

```bash
.venv/bin/runguard compare \
  --input tests/fixtures/stable-improvement.json \
  --baseline baseline --candidate candidate \
  --metric val_f1
```

程式變更提交前執行：

```bash
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/mypy src
.venv/bin/pre-commit run --all-files
```

Integration test 會從 PATH 呼叫 `runguard`；未 activate venv 時請先
`export PATH="$PWD/.venv/bin:$PATH"`，否則該測試會以 `FileNotFoundError` 失敗。

Ruff 設定為 Python 3.11、88 字元、`E/F/I`；mypy 採 strict。
CI 執行 pytest、Ruff 與 mypy；pre-commit 包含 Ruff lint 與 format。

測試須涵蓋變更涉及的方向語意、缺值、重複配對、可重現性與 provenance；
統計計算需有獨立 reference expectation。純文件變更檢查內容、連結與範例即可。
只回報實際執行的檢查結果。

## 8. 已知落差與管理待辦

以下為 2026-12-24 本機盤點，尚未修復。修改相關區域時重新確認並更新此清單。

| 項目 | 待處理內容 |
| --- | --- |
| Milestone 狀態 | M1、M3 與 v0.1 已 merge，但規格仍寫 Active；確認各自的 release gate 後改為 Completed |
| 本機 `.venv` | 專案搬移後 console scripts 仍指向舊路徑，需重建 |

里程碑只有在規格的 success criteria、驗證、文件、回顧及 release gate 全部滿足後，
才可標記完成。
