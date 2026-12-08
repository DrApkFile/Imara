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

2026-12-08: Clarion has no GNOT/USD feed on Onyx. Plan: the team runs Clarion's 3 attesters posting the real market price via a scheduled bot; disclosed in README. Imara's live instance reads Clarion only; no admin price.

2026-12-08: Conservative contract interpretations pending PRD clarification are recorded in
[QUESTIONS.md](QUESTIONS.md). Q1 prioritizes INV-1: burn the liquidation reserve instead of
creating unbacked IMD after deleting debt. Q2 stops a redemption before a dust-producing partial
when its budget cannot cover a full close. Q3 retains empty-SP redemption fees as dust. Q4 shows
no invented savings APY. Q5 rejects arithmetic outside the checked integer domain. These are
explicit local implementation choices, not approval to deploy or a claim that Q1's specified IMD
liquidator payout has been implemented.

2026-12-08: Final arithmetic review widened the SP reward sum to 128 bits and payout
intermediates to 192 bits so valid low oracle prices work. SP additions enforce refreshed
principal <= P to bound each snapshot's rounding exposure to one base unit per product/sum
operation; claims and withdrawals remain available. This explicit conservative numeric-domain
choice is tracked in Q5. Savings virtual additions use checked uint64 arithmetic even when the
underlying signed balance is at its maximum.

2026-12-08: The demo generator also renames package clauses to `demo`, as required by Gno's
package/path validation (Q6). Only generated metadata differs; protocol logic stays shared.
