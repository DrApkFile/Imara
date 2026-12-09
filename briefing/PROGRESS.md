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
| M5 Price feed | Source audit passed (0.01929% difference vs fresh CoinGecko). Workflow active at DrApkFile/Imara; manual runs 48206867190 attempt 2 and 48212029200 succeeded (the latter verifies the user-updated Secrets) and post-run Clarion readback is ok=true. Initial missing-Secret failure retained, encrypted Secrets configured |
| M6 Deployment | DEMO deployed and active; all T01–T05 on-chain proofs verified, including real 900-block staleness. DEMO price restored after proof. Live realm path independently confirmed absent and withheld for code review. See evidence/M6-demo.md |

M4.1: SP burns full trove debt and pays the existing reserve plus GNOT bonus; empty-SP
redemption fees have separate custody accounting; savings shows cumulative fees and a
block-based realised annualised rate after 22,600 blocks. Demo source generation includes
package-clause renaming. All numeric caps are specified in PRD §3.

The revised DEMO-only M6 scope is complete. Live deployment and T01-live are deferred until
code review, as requested. Every DEMO transaction hash is retained by acceptance ID. The
requested savings proof is in evidence/T04-savings-demo.md; the PRD's existing T04 denotes
SP accounting and its earlier evidence is preserved.
