# Protocol questions (2026-12-08)

Resolved by the user's M4.1 answers on 2026-12-08; see [DECISIONS.md](DECISIONS.md) and
PRD §§3, 6, 9. The original questions below are retained as history and are superseded.
Deployment is authorized only after M5 verifies a fresh Clarion quorum (`ok=true`).

| Question | Accepted answer |
|---|---|
| Q1 | SP burns full debt including reserve; existing reserve IMD and 0.5% GNOT bonus go to liquidator; INV-1 preserved |
| Q2 | Stop before dust-producing partial redemption when the budget cannot cover full net debt |
| Q3 | Explicit `UnallocatedRedemptionFees` custody, visible on `:params`, never inherited by future depositors |
| Q4 | Share price, cumulative fees, simple realised annualised rate since launch; 22,600-block minimum; "realised, not a promise" |
| Q5 | Checked numeric bounds accepted and specified in PRD §3 |
| Q6 | Generated demo package clauses renamed mechanically |

## Original questions (superseded)

- Q1 — Liquidation reserve vs INV-1: §6 pays the 2 IMD reserve to the liquidator while deleting all trove debt. This leaves unbacked circulating IMD and violates supply == sum of trove debt. Safer implementation: burn the reserve on liquidation, pay the specified GNOT bonus, and emit the burned reserve amount. The IMD reserve reward is withheld pending a consistent debt/backing rule. This is a deliberate deviation from §6, not a claim of full acceptance of the specified reserve payout.
- Q2 — Full redemption vs amount budget: a forced full redemption can exceed the requested or available IMD. Safer implementation: fully redeem only if the remaining budget covers all net debt; otherwise stop before that trove. Never overcharge, create dust debt, or jump past a blocking redeemable trove. Reserve is burned on full redemption.
- Q3 — Redemption fees with an empty SP: there are no depositors to receive the gain. Safer implementation: hold these GNOT in the protocol dust counter; future depositors cannot claim past fees.
- Q4 — Savings rate: no time-based rate or APY is specified. Render observed assets, shares and the virtual-offset share price; show rate as unavailable rather than invent an annualized return.
- Q5 — Numeric domain: GRC20 and native balances are signed 64-bit; protocol amounts and totals are capped at MaxInt64. P uses uint64 and S uses checked 128-bit accumulators, with 192-bit payout intermediates. They fail closed with ERR_MATH if an exact result cannot fit their fixed-width domain. A new SP deposit is refused if its refreshed principal would exceed P, keeping snapshot exposure per product unit at most one base unit. Existing withdrawals and claims remain available. The PRD does not specify aggregate/precision caps or an accumulator-overflow recovery procedure. No wraparound or silent approximation is used. Fixed-point SP rounding remains in pool custody.
- Q6 — Demo copy metadata: §9 says only config and module files differ, but `gno lint` rejects package `imara` at a path ending in `/demo`. Safer implementation: mechanically rename the generated package clauses to `demo` as well as changing config and module metadata. Protocol behavior stays shared; the PRD's literal-copy wording needs correction.
