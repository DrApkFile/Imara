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
- Attester operations (testnet): the Imara team runs three Clarion attesters. Every bot run
  fetches fresh real GNOT/USD prices from at least two public providers (CoinGecko,
  CoinMarketCap, plus Kraken when reachable and fresh), validates asset identities and
  update timestamps, and refuses fewer than two or a spread above 3% of the lower price.
  Source age ≤300 seconds; median converted to 8 decimals by flooring; no stored-price
  fallback. Each of the three keys submits the median. The 45-minute GitHub workflow
  runs from the user's 2026-12-11 21:47 UTC approval until 2026-12-16 13:00 UTC,
  then pauses. The reduced Onyx fallback window is 2026-12-17 12:00 UTC through
  2026-12-19 00:00 UTC (December 17–18). Both automatic and dispatched runs refuse
  submissions outside these windows, including a per-submission cutoff check.
  It restores mnemonic Secrets into a temporary keybase and removes it on every exit.
  Read-only RPC requests retry up to three times with backoff; preflight reads run
  concurrently. No unknown transaction broadcast is automatically retried.
  Final judging targets mainnet per the user's December 11 update; these attester
  windows and funds are testnet-only. No mainnet deployment is part of this task.
  Budget at most 0.625 GNOT/call (0.025 gas + enforced 0.6 storage cap), 32 calls/day:
  20 GNOT/day/key, 60 total. Fund 149 primary rounds + 48 fallback rounds + one day
  of reserve (32 rounds): 143.125 GNOT/key. Funding transfers are additional.
  Below one day of estimated fees (20 GNOT),
  funded keys still submit and the run exits nonzero after verification. Only an
  individual key unable to pay its own gas/actual storage deposit is skipped; funded
  keys continue. Storage allowance is capped to that key's balance after gas.
  Clarion active freshness is read on-chain (900 blocks at M5 verification); it can change
  under Clarion's own governance. README discloses who controls the testnet attesters.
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
