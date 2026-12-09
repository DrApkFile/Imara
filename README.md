# Imara

**Borrow dollars against your GNOT without selling it, from a contract nobody can ever change.**

Imara is a GNOT-backed dollar (IMD) for Gno.land, built for the Gnome Tavern hackathon.
Lock GNOT, mint IMD, redeem 1 IMD for $1 of GNOT when its price feed is available, and earn from the Stability Pool
and the Savings vault.

> Status: in development. Testnet only (Onyx). Unaudited. Links, numbers and test counts appear
> here only once they are real.

| | |
|---|---|
| Live realm (Onyx) | Not deployed; awaiting code review |
| Demo realm (Onyx) | [Imara DEMO](https://onyx.testnets.gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/demo) |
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
actions when no fresh price is available. The live instance reads Clarion only and has no admin price.
A separate, clearly labelled DEMO instance uses a deployer-set price.

**On testnet, the Imara team runs Clarion's three attesters, posting the median real market price
from CoinGecko and CoinMarketCap (plus Kraken when its public API is reachable and fresh).**
The bot requires at least two fresh providers and refuses more than 3% disagreement.
The first live quorum is verified in [M5 oracle evidence](evidence/M5-oracle.md).
The 15-minute GitHub workflow is active. Its [manual verification run](https://github.com/DrApkFile/Imara/actions/runs/48212029200)
succeeded and Clarion returned `ok=true` afterward. The earlier missing-Secret failure is retained
in the evidence; the three encrypted repository Secrets are now configured.
The feed expires without new posts. See [attester setup and exact Secret names](scripts/attester/README.md).

## Local contracts
The core, Stability Pool, redemptions and savings contracts are deployed on the clearly labelled
DEMO instance. [T01–T05 on-chain proofs](evidence/M6-demo.md) pass, including a real stale-price borrowing rejection. The live instance
is not deployed and awaits code review. See [M4.1 validation](evidence/contracts/M4.1.md)
for the current tests. `evidence/contracts/SUMMARY.json` retains the earlier M4 validation
and storage estimate; it is not an estimate for the changed M4.1 sources.

Liquidations burn the full trove debt from the SP and transfer the existing 2 IMD reserve
plus the 0.5% GNOT bonus to the liquidator (INV-1). Redemptions stop when a full close would exceed the remaining budget, and
fees earned while the SP is empty remain separately accounted as `UnallocatedRedemptionFees`
on `:params`, unavailable to future depositors. Savings uses per-account sIMD shares
with a 1e6 virtual asset/share offset; withdrawals take shares. SP additions must fit the current per-account precision limit shown on `:sp`. Oversized additions fail with `ERR_MATH`. Savings shows share price, total borrow fees to savers and a simple realised annualised rate
since launch, labelled "realised, not a promise"; below 22,600 blocks it shows "not enough history".
The estimate assumes 22,600 blocks/day (8,249,000/year); block times vary.

## License
To be chosen before submission.
