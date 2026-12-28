# Imara

**Imara is Gno.land's own dollar: lock GNOT, mint IMD and keep your upside, under rules written once in code that nobody can ever change.**

**Judges: [JUDGING.md](JUDGING.md)** maps each judging criterion to a file, a page or an on-chain transaction.

[Design choices and roadmap](docs/DESIGN.md) · [Report a security bug privately](SECURITY.md) · [Usage](https://useimara.xyz/usage?instance=live)

**Demo video (2:20):** https://youtu.be/u2dCoIYdWS8

### 60-second judge path (no wallet needed for 1 to 4)

1. **Borrow:** open [Live Borrow](https://useimara.xyz/borrow?instance=live) and type 200 GNOT and 2 IMD. While the price is fresh, the collateral ratio, liquidation price, fee and refundable reserve update as you type, at the real GNOT price. [Demo Borrow](https://useimara.xyz/borrow?instance=demo) does the same at a clearly labelled $1 demo price, so small test amounts work.
2. **Earn:** open [Earn](https://useimara.xyz/earn?instance=live) to see the Stability Pool and the sIMD Savings vault.
3. **System:** switch to [Live System](https://useimara.xyz/system?instance=live) for the real GNOT/USD market price, attester freshness, custody, supply and every trove.
4. **On chain:** the same numbers render straight from the realm on gnoweb: [imara/v2](https://onyx.testnets.gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2) (live) and [imara/demo3](https://onyx.testnets.gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/demo3) (demo).
5. **Proof of real use:** five Adena-signed calls on Demo3 (OpenTrove, AddColl, DepositSP, DepositSavings, WithdrawSavings), each checked against the official Onyx indexer. See [Evidence](#evidence).

To sign a transaction yourself: connect Adena on Onyx (`onyx-1`), get test GNOT from the faucet link in the app, then lock **6 GNOT** and borrow **3 IMD** on Demo. Adena shows gas and storage before you sign.

> Lock GNOT. Mint IMD. Keep your upside, spend your dollars.
> No admin keys. No upgrades. No pause switch.

- **Web app:** https://useimara.xyz (Onyx Live and Demo instances, desktop and mobile; the earlier imara-omega.vercel.app address still works)
- **Live realm:** `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2`
- **Demo realm:** `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/demo3`
- Built for the Gnome Tavern hackathon. **Unaudited.** **Live on gno.land mainnet (`gnoland-1`)** since 2026-12-16: [`imara/v2`](https://gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2), its [oracle](https://gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/oracle/v1) and `mathx`, plus the IMD [payments kit](https://gno.land/p/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/payments/v1) and its [tip jar](https://gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/tipjar/v1) since 2026-12-17, deployed from the 100 GNOT grant ([deploy record](evidence/mainnet-deploy/README.md)). The web app shows a Mainnet option because all three packages read `live`. Use only small amounts you can afford to lose.

![Borrow on the Live instance: 200 GNOT against 2 IMD previews a 314% ratio, the 0.01 IMD fee and the liquidation price before you sign](docs/img/borrow.png)

<sub>Live instance on Onyx testnet, 12 Dec 2026, with the Clarion price fresh from three attesters. Every number is read from the chain.</sub>

| Earn | Redeem | System |
|---|---|---|
| ![Stability Pool and the sIMD savings vault](docs/img/earn.png) | ![Redeeming 0.01 IMD shows the GNOT you get, the fee and which trove pays](docs/img/redeem.png) | ![System totals with the live GNOT/USD price](docs/img/system.png) |

| Custody check and trove ledger | Price feed down: honest freeze | Phone | On chain (gnoweb) |
|---|---|---|---|
| ![Custody covers balances, supply matches debt, every trove listed](docs/img/ledger.png) | ![With no fresh price the app says Frozen and why, and shows no made-up numbers](docs/img/frozen.png) | ![System page on a phone](docs/img/mobile-system.png) | ![The live realm rendered on gnoweb](docs/img/gnoweb.png) |

### Mainnet proof (gnoland-1, 16 Dec 2026)

The mainnet realm is live and its own oracle posts a real GNOT/USD price, signed by three team-run attesters (two of three needed). No mainnet trove has been opened yet and there is no mainnet GnoSwap pool, so these screens show the price, the empty ledger and an unsigned Borrow preview.

| Mainnet System | Mainnet Borrow preview (unsigned) |
|---|---|
| ![Mainnet System page: GNOT/USD $0.04034633 from the Imara oracle with three fresh samples (two required), zero collateral and debt](docs/img/mainnet-system.png) | ![Mainnet Borrow preview: 150 GNOT against 2 IMD previews a 241.11% ratio, a 0.01 IMD fee and a liquidation price of 0.0251 USD per GNOT, before any wallet is connected](docs/img/mainnet-borrow.png) |

| Realm on gno.land | Attester price post on gnoscan |
|---|---|
| ![The imara/v2 realm rendered on gno.land mainnet: Mainnet, Unaudited, price 4034633 from the Imara oracle, zero troves](docs/img/mainnet-realm.png) | ![An attester's Submit call to imara/oracle/v1 on gnoland-1 at block 2335829, posting GNOT/USD 4034633](docs/img/mainnet-attester-post.png) |

<sub>Captured 16 Dec 2026 around 23:30 UTC. Attester post: [E1121EB8…24EFFFB2](https://gnoscan.io/transactions/details?txhash=E1121EB8F93AF61337E87227ABAFD8B51C1F092652DD6A7BA85D645124EFFFB2&chainId=gnoland1).</sub>

![The IMD payments example realm (tip jar) on Onyx testnet, built on the payments kit](docs/img/payments-tipjar.png)

<sub>IMD payments kit, live on mainnet and Onyx testnet at the same paths: any realm can import [`imara/payments/v1`](gno/p/imara/payments/README.md) to accept IMD with payment requests and checkout links. The tip jar above, shown on Onyx, is the example realm. Mainnet has no IMD until its first trove opens, so mainnet payments start then. Unaudited.</sub>

## Why Imara exists

Gno.land has no native dollar.

- **Holders** who need spending money have to sell GNOT and give up their upside.
- **Builders** have nothing stable to price in. A DEX, a game shop or a payroll realm all need a unit that doesn't swing 10% in a day.
- **Bridged stablecoins** would bring outside custody and outside admin keys into a chain built for code anyone can read.

Imara gives Gno.land a dollar backed by GNOT, held in one realm and governed by nothing but its own source.

## How it works

| Step | What happens |
|---|---|
| **1. Borrow** | Lock GNOT in a trove and mint IMD at a **150%** minimum collateral ratio. One-time **0.5%** fee, no interest. A refundable **0.5 IMD** liquidation reserve is added to the debt; minimum net debt is **2 IMD**. |
| **2. Hold the peg** | Anyone can redeem 1 IMD for $1 of GNOT, taken from the lowest-ratio troves that are still above 150%. Redemption needs a fresh price, refuses while the system ratio is under 150%, and charges **0.5%** of the GNOT, paid to Stability Pool depositors. That is the floor under IMD. |
| **3. Stay safe** | A trove under 150% can be liquidated by anyone. The Stability Pool burns IMD to cover its debt and takes its GNOT. Any debt the pool can't cover is shared across the remaining troves. The liquidator gets the 0.5 IMD reserve and a 0.5% GNOT bonus. |
| **4. Earn** | Stability Pool depositors earn liquidated GNOT at a discount, plus redemption fees. sIMD savers receive every borrowing fee. |

Credit where it's due: the trove, Stability Pool and redemption design follows [Liquity](https://github.com/liquity/dev), and the price feed is Clarion v3, built by another Gnome Tavern team.

### The price feed

GNOT/USD comes from **Clarion v3**, another Gnome Tavern project, so Imara is built on the ecosystem and not beside it. Clarion had no GNOT/USD feed on Onyx, so on testnet the Imara team runs Clarion's three attesters.

- The attester bot asks **CoinGecko, CoinMarketCap and Kraken** for a fresh price (Kraken counts only when its last trade is fresh).
- It drops any quote more than **3%** from the median and needs at least two fresh sources to agree before it posts.
- Clarion needs three fresh attesters and enforces a 900-block freshness window at read time.
- **If the price goes stale, risky actions freeze.** Repay, add collateral, close, the Stability Pool and Savings keep working, so nobody is trapped. This was proven on chain ([T05](evidence/T05-demo3.md)).

The live instance has **no admin price**. The Demo instance uses a separate, clearly labelled $1 DemoFeed so that anyone can try every action without market risk.

### No admin, ever

Every parameter is a constant in [`params.gno`](gno/r/imara/v2/params.gno). Gno package paths are immutable, so a published realm's code can't be replaced. There is no owner, no setter, no pause key and no upgrade path. A fix means a new path (`v2`), and the old one keeps its rules.

## What you can do today

- **Borrow:** open a trove, mint more IMD, repay, add or withdraw GNOT, close.
- **Stability Pool:** deposit IMD and earn liquidated GNOT and redemption fees.
- **sIMD Savings:** deposit IMD for shares that grow with borrowing fees. The app shows a realised rate since launch, labelled "realised, not a promise".
- **Redeem:** swap IMD for $1 of GNOT from the protocol, with a fee cap you set.
- **See everything before you sign:** collateral ratio, liquidation price, fee, reserve and system health.
- **Sign with Adena:** every action gets a receipt with its hash and a GnoScan link.
- **Read it on chain:** gnoweb pages for the system, each trove (`:trove/<address>`), the trove list (`:troves`), the pools (`:sp`, `:savings`) and the parameters (`:params`), with one-click transaction links.

## What's proven, and what isn't

**Proven now** (each has evidence below):
- Live v2 and Demo3 are deployed and active on Onyx.
- A real user wallet signed five protocol calls in Adena, all successful and matched against the official indexer.
- The live instance reads a real market price posted by three attesters, with live quorum read back on chain.
- A stale price freezes risky actions while repayment still works (Demo3 T05).
- Liquidation through the Stability Pool, redemption and savings all pass on Demo3 (T01 to T04).

**Not claimed:**
- No independent review of the mainnet deploy. It matches the build rehearsed on a local v1.9.0 node ([evidence](evidence/local-rehearsal-v1.9.0/README.md)); the three mainnet attesters are run by the Imara team, not independent operators.
- Not audited. Testnet only.
- Not a decentralised oracle on testnet: the Imara team runs all three Clarion attesters.
- A small Live IMD/wugnot pool exists on Onyx only ([verified evidence](evidence/gnoswap/README.md); position #31 still active on 2026-12-16); this is not proof of deep liquidity or a stable market price. There is no mainnet pool.
- Public RPC/indexer reads can lag or fail. The app labels the last verified values during refresh; unavailable fields show "—". Usage reports its indexed block coverage.

## Usage

[Usage in the app](https://useimara.xyz/usage?instance=live) shows lifetime trove opens, gross IMD minted, cumulative SP deposits, actual redemptions and distinct participating addresses. Live and Demo totals stay separate. It reads successful indexed transaction events, shows coverage blocks and indexer lag, and keeps labelled verified totals during a refresh failure. Mainnet uses its own indexer only after the existing mainnet availability gate passes. These are activity metrics, not a count of unique people or a liquidity promise.

## Evidence

| What | Where |
|---|---|
| Five Adena-signed calls on Demo3: OpenTrove `1fc396a5…`, AddColl `b8d070c0…`, DepositSP `8f59d39f…`, DepositSavings `078bcc7b…`, WithdrawSavings `955d3b3f…` | [DEPLOYMENTS.md](evidence/DEPLOYMENTS.md), [full-wallet-scan.json](evidence/adena-real/full-wallet-scan.json) |
| Live v2 trove opened at a real Clarion price ($0.0376): 133.63 GNOT for 2 IMD at 200% | [T01-live-v2.md](evidence/T01-live-v2.md) |
| Real market Clarion rounds, three attesters, quorum read back | [DEPLOYMENTS.md](evidence/DEPLOYMENTS.md), [M5-oracle.md](evidence/M5-oracle.md), [oracle-robustness/](evidence/oracle-robustness) |
| Demo3: open, liquidation, redemption, savings, stale-price freeze | [T01](evidence/T01-demo3.md), [T02](evidence/T02-demo3.md), [T03](evidence/T03-demo3.md), [T04 savings](evidence/T04-savings-demo3.md), [T05](evidence/T05-demo3.md), [summary](evidence/M6-demo3.md) |
| Realm deploy transactions (v2, demo3, mathx) | [DEPLOYMENTS.md](evidence/DEPLOYMENTS.md) |
| Browser checks in Chromium, Firefox and WebKit | [evidence/web](evidence/web), [evidence/mn1](evidence/mn1) |
| Code review findings and their tests | [evidence/review](evidence/review), [M4.1 validation](evidence/contracts/M4.1.md) |
| Mainnet preparation | [MAINNET_LAUNCH.md](briefing/MAINNET_LAUNCH.md), [MAINNET.md](briefing/MAINNET.md), [MAINNET_RUNBOOK.md](briefing/MAINNET_RUNBOOK.md), [v1.9.0 rehearsal](evidence/local-rehearsal-v1.9.0/README.md) |

Failed runs and timeouts are kept beside the successful ones on purpose.

## Built properly

| Area | Detail |
|---|---|
| **Protocol** | One Gno realm holds custody. IMD is a GRC20 (`p/nt/grc20`) registered in `grc20reg`; troves and indexes in `avl`; native GNOT through `banker` and `OriginSend`; gnoweb action links with `txlink` |
| **Maths** | No floats. Every multiply-then-divide goes through overflow-safe [`mathx`](gno/p/imara/mathx) (`math/bits`), rounding against whoever withdraws or borrows |
| **Safety** | Checks-effects-interactions on every GNOT send; caller identity only from the realm context; a closed set of error codes; every loop bounded (20 troves per redemption, 10 liquidations per call) |
| **Oracle** | Clarion v3 with a Python attester bot (median plus outlier guard), run by a Cloudflare Worker cron with a GitHub Actions fallback |
| **Frontend** | React, TypeScript and Vite on Vercel, Adena wallet API, read-only Onyx RPC proxy, receipts and recent activity |
| **Tests** | **405 Gno tests**, 238 web tests and 168 attester/operations tests, plus 27 other Python tests and 12 Worker tests ([operations validation](evidence/demo-capacity-20261214/README.md), [web and Worker validation](evidence/hosted-feeds-20261213/README.md)); browser checks in Chromium, Firefox and WebKit |

## What's next

1. **Mainnet IMD/GNOT liquidity:** a small Onyx pool is verified; on mainnet it needs about 60 to 85 GNOT more than the 100 GNOT grant (a 2 IMD trove plus the 100 GNS creation fee).
2. **IMD lending market:** lend and borrow IMD and GNOT.
3. **Pay with IMD:** the separate payments kit and example are built and tested; both are live on mainnet and Onyx ([evidence](evidence/payments/README.md)); next is a first merchant taking real IMD.

The design roadmap separates shipped behavior from future work. Independent review remains a separate prerequisite for larger mainnet amounts.

## Run it

The hosted app is the quickest way to try Imara. To work on it yourself:

```sh
git clone https://github.com/DrApkFile/Imara && cd Imara

# Protocol: run every Gno test (gno toolchain, see briefing/TOOLCHAIN.md)
gno test ./gno/...

# Web app (Node 22.12+); lint, build and test with: npm run lint && npm run build && npm test
cd web && npm ci && npm run dev

# Attester bot, read-only preview from the repo root: fetches real quotes, signs nothing
python3 scripts/attester/bot.py
```

In the browser, set Adena to **Onyx, chain ID `onyx-1`**, RPC `https://rpc.onyx.testnets.gno.land:443`. Without Adena, every public read still works and the Borrow form still previews a trove. More in [web/README.md](web/README.md). Deploying uses `scripts/deploy-onyx.sh`, which appends each result to `evidence/DEPLOYMENTS.md`. Module paths use the placeholder `DEPLOYER_ADDR`; `scripts/set-address.sh <g1addr>` sets it.

## Repo map

- `gno/r/imara/v2`: the live protocol (troves, Stability Pool, redemption, liquidation, redistribution, savings, oracle adapter, gnoweb render). `demo3` is the same code with DemoFeed; `v1` keeps the first deployed source; `mainnet` and `oracle` are the mainnet build.
- `gno/p/imara/mathx`: overflow-safe maths.
- `web/`: the web app. `web/api/position.ts` is its one read-only server function.
- `scripts/attester`: the Clarion attester bot and its tests. `scripts/cloudflare`: the cron trigger.
- `briefing/`: `PRD.md` (the spec), `DECISIONS.md`, `REALITY_SPIKES.md`, `EVENT.md`, `MAINNET.md`, `MAINNET_RUNBOOK.md`, `ROADMAP.md`.
- `evidence/`: transaction hashes, raw outputs, logs and screenshots, named after acceptance IDs.
- `docs/img/`: the screenshots above.
- `JUDGING.md`: each judging criterion mapped to proof. `AGENTS.md`: rules for coding agents.

## Protocol details

Liquidation uses Stability Pool deposits first, then redistributes uncovered debt and collateral to the remaining troves by stake. Pending rewards apply when a trove is touched and show in views. The last trove still needs full pool coverage, because nobody is left to take a redistribution. Redemption skips troves below 150%, refuses while the system ratio is below 150%, and stops before a full close would exceed the remaining amount. Redemption fees earned while the pool is empty are held separately as `UnallocatedRedemptionFees` on `:params` and can't be claimed by later depositors. Savings uses per-account sIMD shares with a 1e6 virtual asset and share offset against inflation attacks; withdrawals take shares. The realised savings rate needs 22,600 blocks of history and assumes 22,600 blocks a day; block times vary.

A single 300 GNOT faucet claim can fund a small Live trove at the current market price; the Borrow page shows the current minimum. The first [v1 deployment](evidence/T01-live.md) is kept with its older parameters; it was replaced to lower the entry cost. Older demo evidence ([demo](evidence/M6-demo.md), [demo2](evidence/M6-demo2.md)) is kept too.

## Oracle operations (testnet)

The [Cloudflare trigger](scripts/cloudflare/README.md) dispatches Live and Demo every 20 minutes at :07, :27 and :47 UTC, with GitHub cron at :17, :37 and :57 as the hosted fallback. Local timers are stopped. Live signing stays in GitHub: a signer skips when its sample is under 450 blocks old and the market median moved less than 0.5%; otherwise it posts the guarded median. Each Live post is capped at 0.625 GNOT (0.025 gas and 0.6 storage). Demo uses a finite batch of locally pre-signed fixed $1 calls, so the imara-dev key stays local; it skips below 300 blocks and normally costs 0.025 GNOT per post ([hosted Demo](briefing/HOSTED_DEMO.md)). Skipped runs spend nothing. Live runs without a laptop until **2027-01-31 00:00 UTC** (exclusive, restarted 2026-12-28); Demo's pre-signed batch stopped at 2026-12-26 00:00 UTC. Every hosted layer enforces these cutoffs. Budget, receipts and hosted proof: [funding coverage](evidence/hosted-feeds-20261213/README.md), [attester setup](scripts/attester/README.md). These signing authorizations and automations are Onyx-only.

## License

[MIT](LICENSE). Free to use, copy and build on.
