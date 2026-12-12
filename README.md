# Imara

**Borrow dollars against your GNOT without selling it, from a contract nobody can ever change.**

Imara is a GNOT-backed dollar (IMD) for Gno.land, built for the Gnome Tavern hackathon.
Lock GNOT, mint IMD, redeem 1 IMD for $1 of GNOT when its price feed is available, and earn from the Stability Pool
and the Savings vault.

> Status: Onyx Live v2 and Demo3 are deployed. Real Adena signing is verified,
> and Live uses a real market price feed. Mainnet deployment is in progress:
> the mainnet variant is built and tested; its Onyx rehearsal oracle awaits
> package approval. Mainnet is not deployed. The current app is testnet only
> (Onyx) and unaudited.

## Try it in 60 seconds

1. Open [Demo Borrow](https://imara-omega.vercel.app/borrow?instance=demo).
   Demo uses a clearly labelled $1 demo price; check that it is fresh.
2. To try a transaction, connect Adena on Onyx in Chromium and get test GNOT
   using the app's faucet link. With at least 6 GNOT plus transaction costs,
   lock **6 GNOT** and borrow **3 IMD**; review and sign in Adena.
3. Open [Earn](https://imara-omega.vercel.app/earn?instance=demo): deposit
   **1 IMD** to the Stability Pool and **1 IMD** to Savings, then withdraw the
   Savings shares. Each action opens its own Adena confirmation.
4. Switch to [Live System](https://imara-omega.vercel.app/system?instance=live)
   to inspect the real market price, attester freshness, custody and supply.
   No wallet is needed to inspect these reads.

These actions have been verified with a fresh user's real Adena signatures;
see [transaction hashes and deployment evidence](evidence/DEPLOYMENTS.md).
The 60-second path assumes Adena and test funds are ready. If RPC reads are
unavailable or the feed is stale, the app reports it; availability is not
guaranteed. Mainnet preparation, pending approval and deployment steps are in
the [mainnet runbook](briefing/MAINNET_RUNBOOK.md).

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
The dedicated [Cloudflare trigger](scripts/cloudflare/README.md) checks every20
minutes at7,27,47 UTC, with a local dispatch backup at12,32,52 and GitHub cron at
17,37,57. Chain signing stays in GitHub. A signer skips only when its own sample
is less than450 blocks old and the fresh market median moved less than0.5%.
Otherwise it posts the real guarded median; skipped triggers spend zero GNOT.
Posting ends **2026-12-16 13:00 UTC**, then pauses until the Onyx fallback
**2026-12-17 12:00 UTC–2026-12-19 00:00 UTC**. Every layer enforces these windows.
Final judging targets mainnet; these automation keys and calls remain Onyx-only.
Each actual post is capped at0.625 GNOT(0.025 gas+0.6 storage). All216 trigger
opportunities/day could post on sufficient price moves: worst135 GNOT/key/day,
405 total. Stable-price skips reduce actual spending; no fixed daily expense is
promised. Recalculate runway from actual balances before any transfer. Funded
keys post/verify before a conservative one-day runway warning fails the run.
DemoFeed uses its separate local20-minute timer; imara-dev stays off GitHub and
Cloudflare. See [Demo freshness](briefing/DEMO_FRESHNESS.md) and
[funding plan](evidence/R0-funding-final.md).
The [mainnet assessment](briefing/MAINNET.md) and
[deployment runbook](briefing/MAINNET_RUNBOOK.md) record the current preparation
and approval gates. The provisional deploy-only estimate is **23 GNOT** including
a 30% buffer; **32 GNOT** covers command caps with that buffer. Activation storage
and the full rehearsal remain pending package approval. Every mainnet transaction
still needs its exact command, gas and maximum deposit shown and explicit approval.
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
