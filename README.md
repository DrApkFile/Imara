# Imara

**Borrow dollars against your GNOT without selling it, from a contract nobody can ever change.**

Imara is a GNOT-backed dollar (IMD) for Gno.land, built for the Gnome Tavern hackathon.
Lock GNOT, mint IMD, redeem 1 IMD for $1 of GNOT at any time, and earn from the Stability Pool
and the Savings vault.

> Status: in development. Testnet only (Onyx). Unaudited. Links, numbers and test counts appear
> here only once they are real.

| | |
|---|---|
| Live realm (Onyx) | — |
| Demo realm (Onyx) | — |
| Web app | — |
| Demo video | — |

## How it works
- **Borrow:** lock GNOT in a trove, mint IMD. Minimum collateral ratio 150%. One-time 0.5% fee.
- **$1 floor:** anyone can redeem IMD for $1 of GNOT, taken from the least-collateralised troves.
- **Stability Pool:** IMD deposits absorb unsafe troves and earn their GNOT at a discount.
- **Savings (sIMD):** borrow fees flow to savers.
- **No admin:** all parameters are constants. Gno package paths are immutable, so the rules can never change.

## Repository
- `briefing/PRD.md`: the spec. `briefing/REALITY_SPIKES.md`: what was checked and how.
- `gno/p/imara/mathx`: overflow-safe maths. `gno/r/imara/v1`: the protocol realm.
- `AGENTS.md`: rules for coding agents.

## Price oracle
Imara reads GNOT/USD from Clarion (another Gnome Tavern project) and stops price-dependent
actions when no fresh price is available. The team plans to run Clarion's three attesters on Onyx with a scheduled bot posting the real market price. The live instance reads Clarion only and has no admin price. The live spike found no GNOT/USD feed; it stays frozen until a fresh quorum exists. A separate, clearly labelled DEMO instance uses a deployer-set price. No attester bot is deployed by this contracts task.

## Local contracts
The core, Stability Pool, redemptions and savings contracts are implemented locally. No protocol
instance has been deployed by this task. See `evidence/contracts/SUMMARY.json` for validation, the local initialized-storage estimate, and retained test runs.

Pending PRD clarification in `briefing/QUESTIONS.md`, liquidations burn the 2 IMD reserve and
pay the GNOT bonus. Redemptions stop when a full close would exceed the remaining budget, and
fees earned while the SP is empty remain protocol dust. Savings uses per-account sIMD shares
with a 1e6 virtual asset/share offset; withdrawals take shares. SP additions must fit the current per-account precision limit shown on `:sp`. Oversized additions fail with `ERR_MATH`. No annualized yield is promised.

## License
To be chosen before submission.
