# Progress

Updated 2026-12-09. This file was absent at the start of M4.1; status below is reconstructed
from the commit history and checked repository evidence.

| Milestone | Verified status |
|---|---|
| L0–L7 | Completed; see REALITY_SPIKES.md and evidence/spikes. mathx already deployed at its final v1 path |
| M1 Core | Implemented locally (0cbba2c) |
| M2 Stability Pool / liquidation | Implemented locally (ac2cd54); M4.1 replaces reserve-burning interpretation |
| M3 Redemptions | Implemented locally (bb7c487) |
| M4 Savings | Implemented locally (588b163) |
| M4.1 Answers | Q1–Q6 applied to DECISIONS, PRD, code and tests; final verification recorded in evidence/contracts/M4.1.md |
| M5 Price feed | Source audit passed (0.01929% difference vs fresh CoinGecko). Workflow active at DrApkFile/Imara; manual run 48206867190 attempt 2 succeeded and post-run Clarion readback is ok=true. Initial missing-Secret failure retained, encrypted Secrets configured |
| M6 Deployment | DEMO deployed and active; T01–T04 verified. T05 awaits real stale height 1725416. Live path remains absent and is explicitly withheld for code review. Raw txs under evidence/m6/demo; final push pending |

M4.1: SP burns full trove debt and pays the existing reserve plus GNOT bonus; empty-SP
redemption fees have separate custody accounting; savings shows cumulative fees and a
block-based realised annualised rate after 22,600 blocks. Demo source generation includes
package-clause renaming. All numeric caps are specified in PRD §3.

Remaining M6 proofs: demo T01 open/adjust/close, T02 liquidation and payouts, T03 redemption,
savings deposit/fee accrual (user's M6 T04), stale-price freeze (T05), and T01-live with the
real Clarion price. Preserve all tx hashes. The PRD's existing T04 denotes SP accounting;
record the requested savings proof separately without overwriting that evidence.
