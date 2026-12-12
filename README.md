# Imara

**Borrow dollars against your GNOT without selling it, from a contract nobody can ever change.**

Imara is a GNOT-backed dollar (IMD) for Gno.land, built for the Gnome Tavern hackathon.
Lock GNOT, mint IMD, redeem 1 IMD for $1 of GNOT when its price feed is available, and earn from the Stability Pool
and the Savings vault.

> Status: in development. Testnet only (Onyx). Unaudited. Links, numbers and test counts appear
> here only once they are real.

| | |
|---|---|
| Live realm (Onyx) | [Imara live](https://onyx.testnets.gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2) |
| Demo realm (Onyx) | [Imara DEMO3](https://onyx.testnets.gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/demo3) |
| Web app | [Open Imara](https://imara-omega.vercel.app/) · [Web documentation](web/README.md) |
| Demo video | — |

## How it works
- **Borrow:** lock GNOT in a trove, mint IMD. Minimum collateral ratio 150%. One-time 0.5% fee.
- **$1 floor:** anyone can redeem IMD for $1 of GNOT, taken from the least-collateralised troves.
- **Stability Pool:** IMD deposits absorb unsafe troves and earn their GNOT at a discount.
- **Savings (sIMD):** borrow fees flow to savers.
- **No admin:** all parameters are constants. Gno package paths are immutable, so the rules can never change.

## Repository
- `briefing/PRD.md`: the spec. `briefing/REALITY_SPIKES.md`: what was checked and how.
- `gno/p/imara/mathx`: overflow-safe maths. `gno/r/imara/v2`: current protocol; `v1` retains the first deployed source.
- `AGENTS.md`: rules for coding agents.

## Price oracle
Imara reads GNOT/USD from Clarion (another Gnome Tavern project) and stops price-dependent
actions when no fresh price is available. The live instance reads Clarion only and has no admin price.
A separate, clearly labelled DEMO instance uses a deployer-set price.

**On testnet, the Imara team runs Clarion's three attesters, posting the median real market price
from CoinGecko and CoinMarketCap (plus Kraken when its public API is reachable and fresh).**
The bot attempts all three providers, drops quotes more than 3% from their median,
and requires at least two fresh retained providers within 3% of the final median.
Every source price, failure and dropped outlier is logged.
The first live quorum is verified in [M5 oracle evidence](evidence/M5-oracle.md).
The workflow posts every 30 minutes from the December 11 approval until
**2026-12-16 13:00 UTC**, then pauses. The reduced Onyx fallback window is
**2026-12-17 12:00 UTC to 2026-12-19 00:00 UTC** (December 17–18). Automatic
and dispatched runs both enforce these cutoffs before each submission. Final
judging now targets mainnet per the user's update; this operation remains Onyx-only.
The current maximum is 0.625 GNOT/call (0.025 gas + 0.6 storage):
**30 GNOT/day per attester, 90 total** at 48 rounds/day. The previously funded
143.125 GNOT/key covers about 4.77 days at that ceiling. Recalculate remaining
primary/fallback/reserve needs from actual balances before further transfers;
see [current operations evidence](evidence/oracle-robustness/README.md).
Below 30 GNOT, funded keys submit/verify, then fail loudly for low runway.
Transfer fees and DemoFeed refresh costs are additional. Demo refresh stays local; imara-dev must never enter GitHub. Replacement
options await approval in [Demo freshness plan](briefing/DEMO_FRESHNESS.md).
The mainnet read-only assessment and **60 GNOT deploy-only planning target** are
in [MAINNET.md](briefing/MAINNET.md). No mainnet deployment has been made.
The earlier [R6 verification run](https://github.com/DrApkFile/Imara/actions/runs/48301836714)
succeeded with `ok=true`. Earlier failures are retained in the evidence; all three
encrypted repository Secrets are configured.
The feed expires without new posts. See [attester setup and exact Secret names](scripts/attester/README.md).

## Local contracts
The current protocol is deployed on live v2 and the clearly labelled DEMO3 instance.
Minimum net debt is 2 IMD and the liquidation reserve is 0.5 IMD. A single 300 GNOT
faucet claim can fund a small trove at the verified market price; check the web
preview for the current minimum, plus transaction costs.
[Live v2 T01 proof](evidence/T01-live-v2.md) records a real Clarion-priced
133.633646 GNOT / 2 IMD open at 200% ICR.
The [first v1 deployment](evidence/T01-live.md) retains its 500 GNOT / 10 IMD
requested trove and its old parameters; it was replaced to lower the faucet entry cost.
Demo3 [T01](evidence/T01-demo3.md), [T02](evidence/T02-demo3.md),
[T03](evidence/T03-demo3.md) and [savings](evidence/T04-savings-demo3.md) proofs pass;
[T05](evidence/T05-demo3.md) proves a real stale-price freeze and repayment.
See the [deployment summary](evidence/M6-demo3.md). The [old demo evidence](evidence/M6-demo.md)
is retained. Live v2 has no privileged price setter. See [M4.1 validation](evidence/contracts/M4.1.md)
for historical validation; current finding-specific tests and lint are in
[evidence/review](evidence/review). `evidence/contracts/SUMMARY.json` retains the earlier M4 validation
and storage estimate; it is not an estimate for the changed M4.1 sources.

Reviewed source uses available SP deposits first, then redistributes uncovered debt and
collateral to surviving trove stakes. Pending rewards apply on touch and appear in views.
The existing 0.5 IMD reserve and 0.5% GNOT bonus go to the liquidator. The final trove
still needs full SP coverage because it has no redistribution recipient. Redemptions skip
troves below MCR and refuse when TCR is below MCR. These changes are deployed in v2 and demo3. Redemptions stop when a full close would exceed the remaining budget, and
fees earned while the SP is empty remain separately accounted as `UnallocatedRedemptionFees`
on `:params`, unavailable to future depositors. Savings uses per-account sIMD shares
with a 1e6 virtual asset/share offset; withdrawals take shares. Reviewed SP additions use the MaxInt64 amount/aggregate bounds with no P-based deposit cap. Savings shows share price, total borrow fees to savers and a simple realised annualised rate
since launch, labelled "realised, not a promise"; below 22,600 blocks it shows "not enough history".
The estimate assumes 22,600 blocks/day (8,249,000/year); block times vary.

## License
To be chosen before submission.
