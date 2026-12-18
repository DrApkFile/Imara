# Judging guide

Imara is Gno.land's own dollar: lock GNOT, mint IMD and keep your upside, under rules written once in code that nobody can ever change.

This page maps each Gnome Tavern judging criterion to where Imara meets it, with a file, a page or a transaction you can check. Imara runs on **Onyx testnet (`onyx-1`)**, where most of the evidence below comes from, and is **live on gno.land mainnet (`gnoland-1`)** at [`imara/v2`](https://gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2) since 2026-12-16 ([deploy record](evidence/mainnet-deploy/README.md)). Imara is unaudited.

**Demo video (2:20):** https://youtu.be/u2dCoIYdWS8

## 60-second judge path

No wallet needed for steps 1 to 4.

1. **Borrow** · open https://useimara.xyz/borrow?instance=live and type 200 GNOT and 2 IMD. While the price is fresh, the collateral ratio, liquidation price, fee and refundable reserve update as you type, at the real GNOT price ([screenshot](docs/img/borrow.png)). The Demo instance does the same at a labelled $1 price.
2. **Earn** · open https://useimara.xyz/earn?instance=live: the Stability Pool and the sIMD Savings vault, with the realised savings rate labelled "realised, not a promise".
3. **System** · open https://useimara.xyz/system?instance=live: the real GNOT/USD market price from Clarion, fresh attester count, custody, IMD supply and the trove ledger.
4. **On chain** · open https://onyx.testnets.gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2: the realm renders the same totals itself, with transaction links for each action.
5. **Proof of real use** · five Adena-signed calls on Demo3, listed in [`evidence/DEPLOYMENTS.md`](evidence/DEPLOYMENTS.md) under "real Adena signing — verified".

**With a wallet:** connect Adena on Onyx, get test GNOT from the app's faucet link, then on Demo lock 6 GNOT and borrow 3 IMD, deposit 1 IMD to the Stability Pool and 1 IMD to Savings, and withdraw the Savings shares. Each action opens its own Adena confirmation and ends with a receipt.

## 1. Technical quality (40%): correct, clear code that works as described in the deployment

**Deployed and working**

| Where to check | What it shows |
|---|---|
| [imara/v2 on gnoweb](https://onyx.testnets.gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2) | Live realm: custody, collateral, debt, the Clarion price and the system ratio, read from chain |
| [imara/demo3 on gnoweb](https://onyx.testnets.gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/demo3) | Demo realm, same code with a labelled $1 DemoFeed |
| [`evidence/DEPLOYMENTS.md`](evidence/DEPLOYMENTS.md) | Deploy transactions for `mathx`, `v2` and `demo3`, and the five Adena-signed calls with height, arguments, attached GNOT and hash |
| [`evidence/adena-real/full-wallet-scan.json`](evidence/adena-real/full-wallet-scan.json) | Scan of all 87,427 indexed Onyx transactions; each match's raw transaction hashes to its indexed hash |
| [`evidence/T01-live-v2.md`](evidence/T01-live-v2.md) | A live trove opened at a real Clarion price: 133.633646 GNOT for 2 IMD at 200% |
| [T01](evidence/T01-demo3.md), [T02](evidence/T02-demo3.md), [T03](evidence/T03-demo3.md), [T04](evidence/T04-savings-demo3.md), [T05](evidence/T05-demo3.md) | Demo3: full trove lifecycle; Stability Pool liquidation (liquidator paid 0.5 IMD plus 0.2 GNOT); redemption paying $9.95 for 10 IMD with the fee to the pool; savings; a real stale-price revert while repayment still worked |

**Tests** · the final local validation passed **379 Gno tests**, 193 web tests and 83 attester bot tests ([`evidence/mn1/README.md`](evidence/mn1/README.md)). The Gno tests are named after the invariant or acceptance ID they prove, for example:

| Test | What it proves |
|---|---|
| `TestINV1_supply_equals_trove_debt_after_seeded_adjustments` | IMD supply always equals total trove debt, after every step of a seeded random sequence |
| `TestINV2_custody_after_every_seeded_pool_operation` | The realm's GNOT always covers what it owes |
| `TestINV5_savings_share_price_never_decreases_over_seeded_operations` | sIMD never loses value |
| `TestINV8_T03_redeemer_never_gets_above_dollar_value_after_seeded_redemptions` | Redemption never pays more than $1 of GNOT per IMD |
| `TestINV7_other_callers_cannot_adjust_an_owners_trove` | Only the owner can change a trove |
| `TestT06_native_deposit_refuses_non_user_wrong_denom_two_coins_and_zero` | GNOT deposits from a non-user call, a wrong coin or several coins are refused |
| `TestT06_first_depositor_inflation_attack_cannot_profit_or_steal_victim_assets` | The classic vault inflation attack fails |
| `TestINV6_T05_frozen_calls_leave_state_and_risk_reduction_works` | A stale price blocks risky calls and still lets users reduce risk |
| `TestOracle_quorum_range_staleness_and_live_admin_refused` | Quorum, price range and freshness are enforced; the live instance has no admin price |

`scripts/web-vectors.py` writes one set of integer test vectors that both the Gno tests (`web_vectors_test.gno`) and the web tests (`web/tests/contract-vectors.json`) check, so the app's previews round exactly like the contract.

**Code** · idiomatic Gno: crossing functions with the caller taken from `cur.Previous()`, GNOT received only through `OriginSend` on a user call, sent through `banker` after state changes, IMD as a GRC20 in `grc20reg`, `avl` trees for every growing map, bounded loops, one closed set of errors, no floats. Files are split by concern in [`gno/r/imara/v2`](gno/r/imara/v2): `trove`, `sp`, `redeem`, `liquidate`, `redistribute`, `savings`, `oracle`, `render`, `params`. Code rules: [`AGENTS.md`](AGENTS.md). Review findings and their tests: [`evidence/review`](evidence/review).

## 2. User appeal (20%): people would want to use or share it

| Where to check | What it shows |
|---|---|
| [Borrow](https://useimara.xyz/borrow?instance=live) | Plain words ("Keep your GNOT. Find your balance."), a live collateral-ratio meter, liquidation price and amount needed to close before you sign |
| Start here strip | Four steps for a new user: get test GNOT, open a trove, deposit to the pool, earn in Savings |
| Live and Demo switch | Try every action safely on Demo with a $1 price, then see the real market on Live |
| Receipts | Every transaction shows its amount, status, hash and a GnoScan link |
| Mobile layout | The same app on a phone ([screenshot](docs/img/mobile-system.png)) |
| Honest states | A stale price shows "Frozen: price unavailable" and why ([screenshot](docs/img/frozen.png)); a slow read shows "—", never a made-up number |

The user is any GNOT holder who wants dollars without selling, and any Gno.land builder who needs a stable unit to price in.

## 3. Creativity (20%): an original idea or a fresh take on Gno.land

- **The first native dollar for Gno.land**, backed by GNOT, with no bridge and no outside custody.
- **"No admin" made real by Gno itself:** parameters are constants, and Gno package paths are immutable, so the published rules can't be swapped. There is no owner, setter or pause key ([`params.gno`](gno/r/imara/v2/params.gno)).
- **Built on another hackathon project:** the price comes from Clarion v3, with three attesters posting a median of real market sources, instead of an admin-set price.
- **Readable on chain:** the realm's `Render` gives gnoweb pages for the system, each trove (`:trove/<address>`), the trove list, the pools and the parameters, with `txlink` buttons to act from gnoweb directly.
- **Fails safe, not shut:** a stale price freezes only the actions that add risk, so nobody is ever locked out of repaying or closing.

## 4. Docs and demo (20%)

| Where to check | What it shows |
|---|---|
| [`README.md`](README.md) | Pitch, 60-second path, screenshots, how it works, evidence, run instructions, repo map |
| [`briefing/PRD.md`](briefing/PRD.md) | The full spec, with invariants INV-1 to INV-8 and acceptance IDs T01 to T06 |
| [`briefing/DECISIONS.md`](briefing/DECISIONS.md), [`briefing/REALITY_SPIKES.md`](briefing/REALITY_SPIKES.md) | Why each choice was made, and what was checked on chain before building |
| [`web/README.md`](web/README.md), [`scripts/attester/README.md`](scripts/attester/README.md) | How the app reads and signs, and how the price feed works |
| [`briefing/MAINNET_LAUNCH.md`](briefing/MAINNET_LAUNCH.md) | The exact mainnet launch steps, fees and storage caps |
| [`briefing/MAINNET_RUNBOOK.md`](briefing/MAINNET_RUNBOOK.md) | The mainnet deployment plan and its approval gates |

## Not claimed

- **No mainnet activity history yet.** The mainnet deploy went live on 2026-12-16 with zero troves; the Onyx deployment carries the transaction history shown above. Its three oracle attesters are run by the Imara team.
- **Not audited.** Testnet only.
- **Not a decentralised oracle on testnet.** The Imara team runs all three Clarion attesters. Posting is automated until 2026-12-16 13:00 UTC, then resumes from 2026-12-17 12:00 UTC to 2026-12-19 00:00 UTC; outside those windows the live price goes stale and risky actions freeze, as designed.
- **A small IMD market on Onyx only.** A Live IMD/wugnot pool on GnoSwap Onyx (1 IMD plus about 25.9 GNOT, [position #31](https://onyx.testnets.gno.land/r/gnoswap/position:id/31), still active when read on 2026-12-16) is verified in [evidence](evidence/gnoswap/README.md). It is not deep liquidity. There is no mainnet pool, so on mainnet the peg rests on redemption alone.
- **No interest-rate or recovery-mode logic.** Borrowing has a one-time 0.5% fee; recovery mode is on the [roadmap](briefing/ROADMAP.md).
- **The web app depends on the public Onyx RPC.** When it is slow the app shows which read failed; the gnoweb pages are a second way to read the same state.
