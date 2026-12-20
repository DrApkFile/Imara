# Safety review, 20 December 2026

A line-by-line read of the code that runs on gno.land mainnet (`gnoland-1`)
before anyone borrows there: the protocol (`imara/v2`, source
`gno/r/imara/mainnet`), its oracle (`imara/oracle/v1`, source
`gno/r/imara/oracle`), `mathx/v1`, the payments kit (`payments/v1`) and the tip
jar (`tipjar/v1`), plus the mainnet attester workflow. This is an internal
review, not an independent audit.

**State on mainnet when read (20 Dec 2026, realm page):** 0 troves, 0 IMD
debt, 0 GNOT held, 0 in the Stability Pool and savings. Nothing is at risk
today. The findings matter once people borrow.

**Deployed packages cannot be changed.** Gno package paths are immutable, so
every fix here is a new version: `imara/oracle/v2` (`gno/r/imara/oracle-v2`)
and `imara/v3` (`gno/r/imara/mainnet-v3`). The deployed sources
(`gno/r/imara/mainnet`, `gno/r/imara/oracle`, `gno/r/imara/v2`) are left
exactly as deployed, so the launch-sheet digests still match. Nothing on this
branch is deployed.

## Findings

| ID | Severity | Finding | Status |
|---|---|---|---|
| H-1 | High | All three oracle keys sit in one place and sign one number | Open (operations) |
| H-2 | High | Nothing liquidates unsafe troves on mainnet | Open (operations) |
| H-3 | High | The price feed stops on 26 Dec; the protocol then freezes | Open (operations) |
| O-1 | Medium | With one attester silent, one bad attester moves the price halfway | Fixed in `oracle/v2` |
| SP-1 | Medium | Stability Pool depositors can leave just before a loss | Fixed in `v3` |
| E-1 | Medium | Price lag lets redeemers take more than $1 of GNOT per IMD | Open (design) |
| L-1 | Low | Redemption fees paid while the pool is empty are stuck for good | Open |
| L-2 | Low | Savers can deposit just before a large borrow and leave just after | Open |
| L-3 | Low | 20 unsafe troves at the bottom stop redemptions until liquidated | Open |
| L-4 | Low | Trove order ignores pending redistribution rewards | Open |
| R-1 | Info | Main page showed a 20-digit ratio when there is no debt | Fixed in `v3` |

### H-1: one place holds all three oracle keys (High, open)

The oracle accepts a price when 2 of 3 attesters agree, which reads as three
independent signers. In practice the three mnemonics are secrets of one GitHub
repository, restored in one job, and all three post the same consensus number
computed once by `scripts/attester`. Anyone who can change that workflow or read
those secrets controls every attester. The oracle realm also has no way to
replace an attester key: a leaked key stays valid until a new oracle version is
deployed and the protocol moves to it.

Scenario once borrowers exist: a leaked secret set posts GNOT at $10,000 (the
top of the allowed range). The holder opens a trove with a little GNOT and
mints far more IMD than it is worth, or posts $0.0001 and liquidates every
trove.

What would reduce it: hold each key on a different machine or with a different
person (for example one in Actions, one on the team's own computer, one with a
second operator); protect `main` and the workflow files with required review;
and in a future oracle version, refuse a single post that moves far from the
current median.

### H-2: no liquidation bot (High, open)

Liquidation is open to anyone and pays 0.5 IMD plus 0.5% of the collateral,
but gno.land has no outside liquidators yet and the repository runs none for
mainnet. If GNOT falls, unsafe troves stay open, can sink below 100%
collateral, and leave IMD under-backed.

What would fix it: a small bot with its own funded key that calls
`LiquidateBatch` whenever the lowest trove is below 150%, run alongside the
attesters. It spends GNOT on gas, so it needs the owner's yes.

### H-3: price posts stop on 26 December (High once borrowers exist, open)

The mainnet attester job refuses to post after 2026-12-26 00:00 UTC. About 900
blocks later the oracle reports no price and the protocol freezes: no new
borrowing, no collateral withdrawals, no liquidations, no redemptions. Repay,
add collateral and close still work, so borrowers can always leave by paying
back. A freeze during a GNOT fall would let losses build with nobody able to
liquidate. Keep the feed running before inviting borrowers.

### O-1: two fresh samples were averaged with no agreement check (Medium, fixed)

With all three attesters fresh, the median ignores one bad value. With only two
fresh (one attester's post failed or ran out of GNOT), `GetPrice` returned the
midpoint. One bad attester then moved the price halfway to whatever it posted:
$0.04 next to $10,000 gave about $5,000. The old test
`TestOracle_exact_stale_boundary_and_future_height` shows exactly that.

Fix (`gno/r/imara/oracle-v2`): two fresh samples more than 5% apart give no
price, so the protocol freezes instead of trusting either. Three fresh samples
still use the median. Tests:
`TestOracle_two_fresh_samples_that_disagree_freeze_instead_of_averaging`,
`TestOracle_three_fresh_samples_still_outvote_one_bad_attester`,
`TestOracle_pair_spread_boundary_is_inclusive_and_order_free`, and end to end
in v3 `TestReview_O1_disagreeing_pair_freezes_borrowing`.

### SP-1: leaving the pool just before a loss (Medium, fixed)

When a trove is liquidated below 100% collateral, Stability Pool depositors
absorb the loss in proportion to their deposits. `WithdrawSP` had no check, so a
depositor who saw such a trove waiting could withdraw first and leave the whole
loss to those who stayed. (Liquity v1 blocks this the same way.)

Fix (`gno/r/imara/mainnet-v3/sp.gno`): `WithdrawSP` refuses with
`ERR_PENDING_LIQUIDATION` while the riskiest trove can be liquidated at the
current price. It never locks deposits when the price is unavailable or when
the only unsafe trove cannot be liquidated yet. Claiming GNOT gains is not
affected. Tests: `TestReview_SP1_withdrawal_waits_while_a_trove_is_liquidatable`,
`TestReview_SP1_guard_does_not_lock_deposits_when_frozen_or_unliquidatable`.

### E-1: price lag and redemptions (Medium, open)

Attesters post every 20 minutes when the price moved 0.5% or the sample is 450
blocks old, and a sample stays usable for 900 blocks. The redemption fee is a
flat 0.5%. When GNOT rises faster than the feed, the on-chain price is too low,
and a redeemer receives more than $1 of GNOT per IMD; the redeemed borrowers
pay the difference. Options: post more often, or add a fee that rises with
redemption volume (Liquity's base rate) in a future version.

### Low findings (open)

- **L-1:** `distributeSP` parks redemption fees in
  `unallocatedRedemptionFees` when the pool is empty, and nothing ever pays them
  out. Small amounts, but locked for good.
- **L-2:** borrow fees reach savings at once, so a saver can deposit just before
  a large borrow and withdraw just after to take a share of its fee.
- **L-3:** the redemption scan counts unsafe troves toward its 20-trove limit,
  so 20 unliquidated unsafe troves at the bottom block redemptions until someone
  liquidates them.
- **L-4:** the trove index uses stored collateral and debt, without pending
  redistribution rewards, so batch liquidation and redemption order can be
  slightly off after redistributions. `Liquidate` on a named trove still works.

### R-1: no-debt ratio on the main page (Info, fixed)

`Render` printed `TCR (bps): 18446744073709551615` with no debt (seen on the
mainnet page on 20 Dec). v3 prints `— (no debt)`. Test:
`TestReview_R1_render_shows_no_ratio_without_debt`.

## What looks solid

- **Maths:** every multiply-then-divide uses exact 128-bit `mathx` with checked
  results; the pool's sums use fixed 128/192-bit arithmetic with tests against
  independent vectors.
- **Access control:** no admin and no setters on mainnet; the demo price setter
  refuses on the live instance; every trove, pool and savings call acts on the
  caller's own position; GNOT is accepted only from a direct user call with
  exactly one `ugnot` coin.
- **Order of effects:** state is updated before any GNOT leaves, and GNOT goes
  only to the caller or the liquidator.
- **Exits when frozen:** repay, add collateral, close, pool withdrawals and
  savings all work without a price.
- **Invariants under random sequences:** IMD supply equals total debt, GNOT
  held covers everything owed, and pool entitlements never exceed the pool.
- **Payments kit and tip jar:** the payer is always the caller, payment pulls
  only through an allowance the payer gave the merchant realm, requests are
  immutable and paid once, and native coins are refused.

## Moving to the fixed versions

Deploying `oracle/v2` and `imara/v3` creates a new IMD token. The payments kit
and tip jar name `imara/v2` in `payments/v1`, so they would need `payments/v2`
and `tipjar/v2` as well. Mainnet v2 holds nothing today, so the app can point at
v3 without moving anyone's funds. Any deploy waits for the owner's yes after
judging.

## Tests run for this review

`gno test` with Gno v1.9.0 (commit `fc88fda`), the version `gnoland-1` runs:
`gno/r/imara/mainnet-v3` 57 passed, `gno/r/imara/oracle-v2` 18 passed,
deployed `gno/r/imara/mainnet` 53 passed, `gno/r/imara/oracle` 15 passed,
`mathx`, `payments` and `tipjar` passed. The Onyx packages (`v1`, `v2`,
`demo3`) need the Onyx Clarion oracle, which this sandbox cannot download.
