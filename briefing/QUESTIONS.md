# Protocol questions (2026-12-08)

These are explicit conservative interpretations pending PRD clarification. No deployment is authorized.

- Q1 — Liquidation reserve vs INV-1: §6 pays the 2 IMD reserve to the liquidator while deleting all trove debt. This leaves unbacked circulating IMD and violates supply == sum of trove debt. Safer implementation: burn the reserve on liquidation, pay the specified GNOT bonus, and emit the burned reserve amount. The IMD reserve reward is withheld pending a consistent debt/backing rule. This is a deliberate deviation from §6, not a claim of full acceptance of the specified reserve payout.
- Q2 — Full redemption vs amount budget: a forced full redemption can exceed the requested or available IMD. Safer implementation: fully redeem only if the remaining budget covers all net debt; otherwise stop before that trove. Never overcharge, create dust debt, or jump past a blocking redeemable trove. Reserve is burned on full redemption.
- Q3 — Redemption fees with an empty SP: there are no depositors to receive the gain. Safer implementation: hold these GNOT in the protocol dust counter; future depositors cannot claim past fees.
- Q4 — Savings rate: no time-based rate or APY is specified. Render observed assets, shares and the virtual-offset share price; show rate as unavailable rather than invent an annualized return.
- Q5 — Numeric domain: GRC20 and native balances are signed 64-bit; protocol amounts and totals are capped at MaxInt64. P/S accumulators also fail closed with ERR_MATH if an exact result cannot fit uint64. The PRD does not specify aggregate caps or an accumulator-overflow recovery procedure. No wraparound or silent approximation is used. Fixed-point SP rounding remains in pool custody.
