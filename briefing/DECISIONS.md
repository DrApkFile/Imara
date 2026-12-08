# Decision log

| Date | Decision | Why | Alternatives rejected |
|---|---|---|---|
| 2026-12-08 | Build Imara, a Liquity-style GNOT-backed dollar | Gno has no dollar; technical quality is 40%; field is mostly bounty boards | randomness, streams, usage meter, Range Keeper, Pot Luck, First Pour |
| 2026-12-08 | Target: upfront prize (top 16), not retention | user's goal | — |
| 2026-12-08 | Scope = core + Stability Pool yield + Savings (sIMD) + GnoSwap pool; AI autopilot only if time | appeal vs. 9-day budget | borrower-set rates, recovery mode |
| 2026-12-08 | MCR 150%, fixed 0.5% fees, constants only | young, volatile collateral; immutability pitch | Liquity 110% with dynamic base rate |
| 2026-12-08 | Oracle: Clarion v3 GNOT/USD behind an adapter; fail closed | composability; no admin price in the live instance | own admin feed in production |
| 2026-12-08 | Separate demo instance with DemoFeed for the liquidation demo | never push fake prices into a shared oracle | manipulating Clarion |
| 2026-12-08 | P0 liquidation requires SP coverage; redistribution is P2 | time; documented limitation | full Liquity redistribution in P0 |
| 2026-12-08 | Single realm for custody | GNOT held in one realm address keeps INV-2 simple | Liquity's multi-contract split |
| 2026-12-08 | Build agent: Codex (AGENTS.md) | user's choice | — |

2026-12-08: Clarion has no GNOT/USD feed on Onyx. Plan: the team
runs Clarion's 3 attesters posting the real market price via a scheduled bot; disclosed in README.
Imara's live instance reads Clarion only; no admin price.
