# PRD: Imara

Status: v1, 2026-12-08. Single source of truth. Changes go in `briefing/DECISIONS.md` first.

## 1. One line
Borrow dollars against your GNOT without selling it, from a contract nobody can ever change.

## 2. What we ship (scope)
| Pri | Feature | Notes |
|---|---|---|
| P0 | IMD token (GRC20, 6 decimals), mint authority private to the Imara realm | registered in `gno.land/r/nt/grc20reg/v0` |
| P0 | Troves: open, add/withdraw collateral, borrow more, repay, close | one trove per address |
| P0 | Oracle adapter: Clarion `GNOT/USD` (live instance) / DemoFeed (demo instance) | fail closed |
| P0 | Liquidation against the Stability Pool | SP first, then redistribution; see §6 |
| P0 | Stability Pool: deposit, withdraw, claim GNOT gains | Liquity P/S/epoch/scale accounting |
| P0 | Redemptions: 1 IMD → $1 of GNOT from the lowest-NICR troves | sorted trove index |
| P0 | Render dashboard (gnoweb) | home, trove, SP, savings, troves list, params |
| P1 | Savings vault (sIMD), fed by borrow fees | feature 2 from the pitch |
| P1 | Web app (Adena) | Borrow, Earn, Redeem, System pages |
| P1 | IMD/GNOT pool on GnoSwap, created by script | feature 3; needs 100 GNS fee (S3) |
| P1 | IMD payments kit and example merchant | separate pure package/new Onyx realm; existing Live GRC20; no protocol changes |
| P0 | Redistribution when SP coverage is insufficient | Liquity L_GNOT/L_IMD pending rewards |
| P2 | AI yield autopilot | only if P0+P1 are live by day 6 |
| — | Recovery mode, borrower-set rates, multi-collateral | ROADMAP only |

## 3. Units and parameters (testnet values)
- GNOT in ugnot (1e6). IMD in micro-IMD (1e6). Price: USD per GNOT, 8 decimals (Clarion).
- All multiply-then-divide via `gno/p/imara/mathx` (tested against math/big, 2M random cases).

| Param | Value | Why |
|---|---|---|
| MCR (min collateral ratio) | 150% (15000 bps) | GNOT is young and volatile; testnet oracle is thin |
| Borrow fee | 0.5% of the borrowed amount, one-time, added to debt | goes to Savings (P1) or Stability Pool (if Savings not shipped) |
| Liquidation reserve | 0.5 IMD per trove, minted to the realm's reserve | transferred to liquidator on liquidation; burned on close or full redemption |
| Min net debt | 2 IMD | keeps dust troves out of the index |
| Liquidator bonus | 0.5% of the trove's collateral, in GNOT | plus the liquidation reserve |
| Redemption fee | 0.5% of GNOT redeemed | stays with the protocol and goes to SP depositors as GNOT gain |
| Max troves touched per redemption | 20 | gas bound |
| Max liquidations per batch call | 10 | gas bound |
| Oracle min attesters | 3 (Clarion quorum) | |
| Oracle sane range | $0.0001 to $10,000 | anything outside = unavailable |

Enforced numeric bounds (Q5):

| Domain | Enforced bound / behavior |
|---|---|
| Native/token amounts, trove collateral/debt, aggregate collateral/debt, SP deposits/gains, surplus and unallocated redemption fees, savings assets/shares | 0 to 9,223,372,036,854,775,807 base units (MaxInt64); nonzero entry points reject zero |
| Checked unsigned intermediates, savings virtual additions and cumulative fee counter | 0 to 18,446,744,073,709,551,615 (MaxUint64); overflow is `ERR_MATH` |
| SP product P | uint64, initially 1e18; partial offsets rescale by 1e9 until P ≥ 1e9 (at most three rescalings per offset); full depletion resets P and starts a new epoch |
| New/refreshed SP deposit snapshot | compounded principal + addition and aggregate deposits ≤ MaxInt64; checked wide arithmetic, no cap tied to P |
| SP sum S / payout intermediates | checked unsigned 128-bit S and 192-bit products; out-of-domain results fail with `ERR_MATH`; fixed-point remainders stay in SP custody |
| SP gain traversal | current plus five later scales; from the sixth later scale the maximum representable entitlement is zero |
| Savings display history | launch block to current block; no rate below 22,600 elapsed blocks; unrepresentable display rate is explicitly unavailable |
| Per-call traversal | at most 20 troves inspected by redemption/list page, 10 liquidated per batch, six radix steps per wide division, five scale steps per wide gain |

Parameters are constants in code. There is no admin setter in the live instance. That is the pitch.

## 4. Roles and identity
- Trove owner = `cur.Previous().Address()` at the time of the call. Never a caller-supplied address.
- Calls that attach GNOT (`OpenTrove`, `AddColl`) require `cur.Previous().IsUserCall()` and read
  the amount from `unsafe.OriginSend()` (exactly one coin, denom `ugnot`, amount > 0).
- No admin in the live instance. The demo instance has exactly one privileged action,
  `SetDemoPrice`, restricted to the deployer address, and every page says DEMO.

## 5. Oracle
`type PriceSource interface { Price() (price uint64, ok bool, source string) }`
- Live instance: Clarion v3 `GetPrice("GNOT/USD")`; ok only if Clarion ok, attesters ≥ 3,
  price in sane range.
- Attester operations (testnet): query at least three independent market providers
  concurrently (CoinGecko, CoinMarketCap, Kraken; add validated listings when
  available). Validate GNOT identity and source timestamps (age ≤300 seconds).
  Median-filter quotes: drop sources more than 3% from the initial median;
  require at least two distinct retained providers within 3% of the final median.
  Log every source, price, failure and drop. Floor the median to 8 decimals; no
  stored-price fallback or manual Clarion price. Each of three keys submits it.
  Trigger via dedicated Cloudflare Worker every20 minutes at7,27,47 UTC, local
  systemd dispatch backup at12,32,52 and GitHub cron at17,37,57. Chain signing
  stays in GitHub. All attester layers run continuously until the exclusive cutoff
  2026-12-22 00:00 UTC, with no December 16–17 pause.
  Gate dispatched and scheduled runs, key restoration and each submission by
  this window. Retry read-only RPC queries three times with backoff, fetch
  preflight reads concurrently, and never retry an unknown transaction broadcast.
  Restore Secrets only into an ephemeral keybase and remove it on every exit.
  The tested Onyx Submit uses explicit simulation-skip with the measured20M gas
  limit and strict fee/storage caps; print the exact command before each signing.
  Skip a signer only when its own on-chain sample age is strictly<450 blocks
  and the new fresh market median differs strictly<0.5% from its sample. No prior
  sample or either threshold reached requires a post. Log all decisions; verify
  fresh quorum even with skipped unchanged samples. Skips spend zero GNOT.
  Budget ≤0.625 GNOT/call (0.025 gas +0.6 storage), up to216 daily opportunities
  per key across all trigger sources: worst case135 GNOT/day/key,405 total/day
  when prices move enough on every opportunity. Stable-price heartbeats cost less.
  One-day conservative low-runway warning is135 GNOT/key;
  funded keys still submit before reporting the warning. Skip only an individual
  key unable to pay its own gas/actual storage; cap storage to its available funds.
  Recalculate cutoff funding from verified rolling 48-hour receipts and current
  bank balances. Operational forecasts use measured net storage/gas, observed
  posting rate floored at healthy 450-block demand, Demo72/day, and20% reserve.
  The216-opportunity bound above is a ceiling, not expected spending. Health
  alerts on projected exhaustion, low reserve, stale cost data and failed reads.
  The900-block freshness interval measured54m06s on December11; a20-minute
  external cadence leaves margin for delay. Freshness is enforced in blocks;
  neither configured schedules nor skipped posts establish an uptime SLA.
  imara-dev must never be put in GitHub. Demo's hosted runner submits only a
  finite batch of locally signed, fixed$1 Onyx Demo3 calls (no native send,
  no arbitrary signing key), held in GitHub Secrets. Cloudflare dispatch and
  GitHub cron share workflow concurrency. Save a durable artifact intent before
  each single broadcast; an unresolved current-nonce intent blocks another send.
  A consumed nonce is reconciled read-only before choosing the next signed call.
  Signature capacity must cover all remaining hosted trigger opportunities plus
  20% reserve, even if every fallback were paid. Report the normal paid-post
  forecast separately. Read-only health includes the dev wallet, protected Demo
  budget, spendable buffer and prioritized Live top-up advice; never count an
  announced incoming credit before it is observed or automatically transfer it.
  Stop at December22 00:00 UTC; skip a correct fresh Demo price younger than300
  blocks. Local timers are stopped for the hosted proof, and remain an explicitly
  enabled recovery option. Cap0.035 GNOT/call (0.025gas+0.01storage),
  72/day:2.52 GNOT/day maximum,1.8/day at observed unchanged-storage cost.
  Longer-freshness Demo is deferred until after mainnet, subject to approval.
  Never send a Demo price to Clarion.
  Mainnet requirement: MN0 is read-only planning in MAINNET.md. No mainnet
  broadcast without exact command, gas and max deposit followed by explicit yes.
  MN1 now authorizes implementing/testing the minimal oracle, generating a
  mainnet v2 variant with quorum2, new local mainnet keys, an Onyx-only rehearsal,
  measured budget, hidden mainnet web selection and MAINNET_RUNBOOK.md. Mainnet
  broadcasts remain unauthorized without a later exact command and explicit yes.
  Current Onyx Live/Demo contracts keep their existing three-attester rule.
- Demo instance: DemoFeed with a deployer-set price and the block height it was set; ok only if
  set within the last 900 blocks.
- **Frozen mode** when !ok: OpenTrove, Borrow, WithdrawColl, Liquidate, Redeem revert with
  `ERR_ORACLE_UNAVAILABLE`. Repay, AddColl, CloseTrove, all SP and Savings calls still work.
  A user can always reduce risk and get out.

## 6. Mechanics
**Open / adjust.** debt = requested + fee + reserve (reserve only at open). After the change,
ICR ≥ MCR at the current price, net debt ≥ min. Mint requested to the user, fee to Savings
(or SP), reserve to the reserve account.

**Close.** Owner repays debt − reserve (burned from owner), reserve is burned from the reserve
account, collateral sent back.

**Liquidate(addr) / LiquidateBatch(n).** Allowed when ICR < MCR. Lowest ICR = lowest NICR at a
given price, so batch walks the index from the bottom.
Offset: the SP's IMD absorbs the FULL trove debt (including the reserve) and is burned; the SP depositors receive the
collateral minus the liquidator bonus as GNOT gain; the liquidator gets the 0.5% GNOT bonus
and the existing 0.5 IMD reserve by transfer. The reserve is not burned again: total supply and
aggregate trove debt both decrease by the full trove debt, preserving INV-1.
SP offsets min(available deposits, full debt); collateral after bonus is split in that
proportion. Remaining debt and collateral go to surviving troves via cumulative L_GNOT /
L_IMD per normalized stake. Pending rewards apply on every trove touch; views include them.
Stake = collateral * totalStakesSnapshot / totalCollateralSnapshot after a liquidation;
snapshot both totals after each liquidation. Pending pools are included in aggregate debt
and collateral. Fixed-point dust stays assigned to those pools; the final survivor receives
all remaining dust. With no surviving recipient, insufficient SP coverage remains refused.


**Redeem(amount, maxFeeBps).** Burns `amount` IMD from the caller and pays GNOT worth `amount`
at the oracle price minus the redemption fee, taken from troves in ascending NICR order,
skipping troves with ICR < MCR. Refuse when system TCR < MCR with
`ERR_TCR_BELOW_MCR`. Exact MCR is eligible; ratios include pending rewards. If a partial redemption would leave net debt below the minimum,
fully redeem it only if the remaining requested budget covers all its net debt; otherwise stop
before that trove without creating dust or skipping it. On full redemption burn net debt from
the redeemer and reserve IMD from the reserve account, close the trove and credit the owner's
leftover collateral to a surplus balance claimable with `ClaimSurplus`. Stops after inspecting 20 troves;
returns the amount actually redeemed. Redemption fees earned with no SP deposits are retained
as `UnallocatedRedemptionFees` (ugnot), shown on `:params`, included in custody and excluded
from future depositors' gains.

**Stability Pool.** Liquity's product-sum algorithm ("Scalable Reward Distribution with
Compounding Stakes"): running product P, sum S, epoch and scale, per-depositor snapshots.
Deposit and withdraw pay out pending GNOT gains first. A depositor can never withdraw more than
their compounded deposit.

**Savings (P1).** sIMD shares, assets = IMD held by the vault. Fees minted into the vault raise
the share price. Use virtual shares and assets (offset 1e6) against the first-depositor
inflation attack. Deposit rounds shares down; withdraw rounds assets down. Track cumulative
borrow fees minted to the vault (exclude donations and deposits). The savings page shows
share price (IMD per share, with virtual offset), total fees to savers and the simple realised
annualised rate since deployment: `(current share price / launch share price − 1) ×
8,249,000 / elapsed blocks`, labelled "realised, not a promise". Launch share price is 1 IMD/share.
The estimate uses 22,600 blocks/day × 365; block times vary, so this is not a wall-clock return.
Below 22,600 blocks show "not enough history". Compute with checked integer maths, without
compounding; disclose when a display value cannot be represented.

**Trove index.** avl tree keyed by `zero-padded NICR + ":" + address`. Re-key on every change
to coll or debt. NICR does not change with price, so the order stays valid.

## 7. Invariants (each one has a test, see AGENTS.md)
- **INV-1 Supply.** IMD total supply == Σ stored trove debt + pending redistribution debt. (Every IMD minted is someone's debt.)
- **INV-2 Custody.** Realm ugnot balance == Σ stored trove coll + pending redistribution collateral + SP unclaimed gains + surplus + dust
  counter + UnallocatedRedemptionFees. Never less.
- **INV-3 Safety.** After Open/Borrow/WithdrawColl, the trove's ICR ≥ MCR.
- **INV-4 Mint/burn paths.** Only Open/Borrow (+fee/reserve) mint. Only Repay/Close/Redeem/
  SP offset burn.
- **INV-5 Savings.** sIMD share price never decreases.
- **INV-6 Frozen.** With the oracle unavailable, no price-dependent call changes state.
- **INV-7 Identity.** Nobody can act on another address's trove, SP deposit or savings.
- **INV-8 Redemption value.** A redeemer never receives more than $1 of GNOT per IMD.

## 8. Errors (closed set; panics carry exactly one of these codes)
`ERR_NOT_USER_CALL, ERR_BAD_SEND, ERR_TROVE_EXISTS, ERR_NO_TROVE, ERR_BELOW_MCR,
ERR_TCR_BELOW_MCR, ERR_BELOW_MIN_DEBT, ERR_ORACLE_UNAVAILABLE, ERR_NOT_LIQUIDATABLE, ERR_SP_INSUFFICIENT,
ERR_INSUFFICIENT_IMD, ERR_FEE_TOO_HIGH, ERR_NOTHING_TO_REDEEM, ERR_AMOUNT_ZERO,
ERR_MATH, ERR_NOT_DEPLOYER, ERR_DEMO_ONLY`

The approved MN1 minimal oracle has a separate closed set in its `errors.gno`:
`ERR_NOT_USER_CALL, ERR_BAD_SEND, ERR_NOT_ATTESTER, ERR_BAD_SYMBOL,
ERR_BAD_PRICE, ERR_BAD_HEIGHT`. These do not change protocol errors above.
Its scalar `GetAttestation(address)` and Render expose copies/status, without
mutable state or stored history. Mainnet web selection stays hidden until the
correct mainnet chain and all three exact package paths report live.

## 9. Deployments
| Instance | Path | Price source | Purpose |
|---|---|---|---|
| live | `gno.land/r/<addr>/imara/v2` | Clarion GNOT/USD | the real protocol |
| demo | `gno.land/r/<addr>/imara/demo3` | DemoFeed | liquidation and redemption demo for the video |
| math | `gno.land/p/<addr>/imara/mathx/v1` | — | pure maths |
Same source; `scripts/build-instances.sh` writes the two realm dirs from `gno/r/imara/v2` with a
different `config.gno`, module metadata and mechanically renamed `demo3` package clauses;
protocol behavior stays shared.

## 10. Render pages
`/` system health (total coll, debt, TCR, price + source + freshness, SP size, savings rate,
frozen banner) · `:trove/<addr>` · `:troves` (sorted, paged) · `:sp` · `:savings` · `:params`.
The trove page shows IMD needed to close (effective debt minus reserve), the owner’s
IMD balance, and any shortfall.
Every action has a gnoweb call link (`p/moul/txlink`) so the app works without our web UI.

Web state: no-trove and zero token/share balances are normal. Read fields fail
independently with exact request details; Open validates fresh price, params and
GNOT balance without depending on optional SP/savings reads. URL instance wins
over localStorage. Unfinished page forms persist with guarded storage access,
cleared after confirmed success. Remember only connected flag/address; silent
GetAccount restores only the same address on Onyx, with no connection popup.
After an included successful transaction, wait for a later chain height and
refresh all reads. No transaction is resubmitted by this polling.
Browser RPC reads use uncached same-origin proxies to the canonical Onyx status,
abci_query and tx endpoints. Automatic refresh waits for active reads to settle;
wallet signing continues to use the canonical Onyx network URL.
Borrow reads collateral, debt, IMD balance, close requirement and surplus together
from the official Onyx gnoweb :trove/address Render through a fixed read-only
same-origin API. Show that source and independent field errors; never turn a
failed field into zero. Other account reads remain independent. Onyx's native
transaction index is disabled: verify inclusion and the exact hash through the
official indexer, then wait for its height to pass the transaction height.
Every action shows amount, state, hash when available, copy control and an Onyx
explorer link. Persist the latest30 public activity records per connected address
locally, including failed hashes; no keys. Recent activity describes this browser's
transactions and does not claim to be complete chain history.

The Usage web page aggregates successful indexed chain events since each realm
activation: lifetime trove opens, gross IMD minted (including fees/reserves),
cumulative SP deposits, actual redemptions and distinct participating addresses.
It shows network/realm, coverage blocks and indexer lag; failed or incomplete
reads never become zero. Cached verified snapshots remain labelled when stale.
No on-chain counter or protocol change is required.

## 11. Acceptance (rubric → test/evidence IDs)
| ID | Criterion | Proof |
|---|---|---|
| T01 | open/adjust/close works and respects MCR | tests + evidence/T01 tx hashes |
| T02 | liquidation pays SP and liquidator correctly | tests + demo instance tx |
| T03 | redemption floor holds (INV-8) | property test + demo tx |
| T04 | SP accounting matches a reference model over random sequences | property test |
| T05 | frozen mode (INV-6) | tests |
| T06 | attacks refused: MsgRun deposit, spoofed owner, dust, inflation attack | adversarial tests |
| U01 | web app: borrow in ≤ 3 clicks with Adena | demo video |
| C01 | "immutable dollar" + composes Clarion and GnoSwap | README + live links |
| D01 | README judge path ≤ 60 s from gnoweb link | clean-clone audit |

## 12. Demo script (video, ≤ 2.5 min)
1. Problem (10 s). 2. Open trove on the live instance with Adena (30 s). 3. Switch to the demo
instance: price drops, trove turns red, someone calls Liquidate, SP depositors' GNOT gain
appears (45 s). 4. Redeem 10 IMD for $10 of GNOT (20 s). 5. Savings rate ticks up from fees
(15 s). 6. gnoweb source tab: "this code can never change" (15 s).
