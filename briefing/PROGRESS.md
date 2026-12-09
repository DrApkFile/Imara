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
| M6 Deployment | Reviewed DEMO2 and live v1 deployed and active. DEMO2 T01–T05 verified including real 900-block staleness; price restored. Live real-Clarion T01 passed. See evidence/M6-demo2.md and evidence/T01-live.md |

M4.1: SP burns full trove debt and pays the existing reserve plus GNOT bonus; empty-SP
redemption fees have separate custody accounting; savings shows cumulative fees and a
block-based realised annualised rate after 22,600 blocks. Demo source generation includes
package-clause renaming. All numeric caps are specified in PRD §3.

The revised DEMO-only M6 scope is complete. Live deployment and T01-live are deferred until
code review, as requested. Every DEMO transaction hash is retained by acceptance ID. The
requested savings proof is in evidence/T04-savings-demo.md; the PRD's existing T04 denotes
SP accounting and its earlier evidence is preserved.

## Review of 14230fd — 2026-12-09

- R0: fee boundary measured on-chain (20,000ugnot at 20M requested gas); chosen
  25,000ugnot. Actual storage deposits 512,200–512,800ugnot are included in the
  625,000ugnot per-call budget. Bot refuses under three days (90 GNOT). Default-branch
  workflow is manual outside [December 17, December 22), every 30 minutes inside.
  Funding transfers explicitly paused by user; no transfers have occurred.
- R1: SP-first liquidation plus normalized stakes and cumulative redistribution,
  pending rewards in views and on every mutation; seeded custody/supply tests pass.
- R2: removed P-based SP cap; large deposit after scale change test passes.
- R3: skip ICR < MCR; refuse TCR < MCR with ERR_TCR_BELOW_MCR; boundary tests pass.
- R4: custody mismatch displays warning/deficit; display ratio overflow unavailable.
- R5: owner balance versus effective debt minus reserve; shortfall displayed.

Each finding commit passed gno test ./gno/... and gno lint ./gno/...; R0 also passed
Python bot tests. DECISIONS.md and PRD.md reflect the revised behavior. Old demo proofs
are retained and apply only to the old immutable demo deployment. demo2 is generated
locally; its deployment and T01–T05 rerun, live v1 deployment and T01-live remain pending.
No new live hashes or successful acceptance runs are claimed. See review/R0 costs and
proposed funding commands. The funding plan covers the feed; live collateral and package
storage need a separate budget. README keeps the working old demo link until replacement.

Final combined verification passed for live source, old demo, generated demo2,
mathx and spikes; gno lint passed and all 17 discovered Python bot tests passed.
Logs: evidence/review/final/tests-final.log, lint-final.log, bot-tests-final.log.
Two failed registry-test attempts are retained beside the successful focused and final runs.

## Reviewed deployment — 2026-12-09 (in progress)

Both demo2 and live v1 are deployed and active. Demo2 addpkg:
`cAO67+qXJ+t7in+JN1YMx9dpOCoKkuwMGfGFvxbErr8=` (1729731).
Live v1 addpkg: `bwDPXtJVHL3FAZQ9ImqtcAqC/L2v1VfOOZUKh6JbLjk=` (1729744).
Demo2 T01–T04 passed. T05 waits for actual height 1731106, from a price set at
1730205. A timed-out T02 deposit was found in block 1729766 and never duplicated;
T04's pre-signing local keybase lock failure was retained and resumed serially.

Live T01 passed: 500 GNOT collateral, 10 IMD requested, 12.05 IMD debt at the real
Clarion price 0.03772370 USD/GNOT. Open tx
`xk2jn/AOJ65IC+yuj6WewqNSHjKn9WgChlvUZlLkWBQ=` (1730304).
Custody and supply readbacks match; see evidence/T01-live.md.

Confirmed 300 GNOT faucet top-up raised imara-dev to 460.3164 GNOT. User prioritizes
deployments and a 100 GNOT deployer reserve over feed funding. Reclaimed 80 GNOT from
the old demo trove at its explicitly labelled $10 DemoFeed price (10 GNOT retained)
and moved 175 GNOT from attester 1 to imara-dev for live collateral. After live open,
imara-dev has 105.9469 GNOT; remaining fees and feed top-ups are pending T05.

User changed the warning threshold to ONE day (30 GNOT estimated), and explicitly
requires price submissions before a loud failure. Each funded key submits even if
another key is empty; storage is capped to the key's balance after gas. Revised 150
GNOT per-attester target supersedes earlier targets; exact shortfall will follow final costs.

## Deployment complete — 2026-12-09

Demo2 T01–T05 and live T01 all passed. Actual frozen borrow rejection at height
1731121; repayment at 1731123; demo price restored at 1731125. Final Clarion refresh
posted all three keys and returned quorum 3, ok=true at 0.03776761 USD/GNOT. Its
nonzero bot exit was the intended low-runway alarm, after successful submissions.

Final wallet balances: imara-dev 100.000000 GNOT; attesters 9.155834 / 9.155833 /
9.155833 GNOT. Deployer reserve preserved. All funds above that reserve, after
transaction fees, were distributed. Exact shortfall to 150 GNOT per key is
422.532500 GNOT before future transfer fees. See evidence/R0-funding-final.md.

Tests: gno test ./gno/... and gno lint ./gno/... pass; all 23 current bot tests pass.
Relevant deployed source files match local source in both immutable realms. All failed
runs and the successful reconciliation are retained. README links now point to live v1
and demo2. The new one-day warning posts prices first and fails loudly afterward;
funding failures only skip the individual unfunded key. No additional claims or
unrequested pool creation were attempted.
