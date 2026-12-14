# Decision log

| Date | Decision | Why | Alternatives rejected |
|---|---|---|---|
| 2026-12-08 | Build Imara, a Liquity-style GNOT-backed dollar | Gno has no dollar; technical quality is 40%; field is mostly bounty boards | randomness, streams, usage meter, Range Keeper, Pot Luck, First Pour |
| 2026-12-08 | Target: upfront prize (top 16), not retention | user's goal | — |
| 2026-12-08 | Scope = core + Stability Pool yield + Savings (sIMD) + GnoSwap pool; AI autopilot only if time | appeal vs. 9-day budget | borrower-set rates, recovery mode |
| 2026-12-08 | MCR 150%, fixed 0.5% fees, constants only | young, volatile collateral; immutability pitch | Liquity 110% with dynamic base rate |
| 2026-12-08 | Oracle: Clarion v3 GNOT/USD behind an adapter; fail closed | composability; no admin price in the live instance | own admin feed in production |
| 2026-12-08 | Separate demo instance with DemoFeed for the liquidation demo | never push fake prices into a shared oracle | manipulating Clarion |
| 2026-12-08 | P0 liquidation requires SP coverage; redistribution is P2 | time; documented limitation | full Liquity redistribution in P0 |
| 2026-12-08 | Single realm for custody | GNOT held in one realm address keeps INV-2 simple | Liquity's multi-contract split |
| 2026-12-08 | Build agent: Codex (AGENTS.md) | user's choice | — |

2026-12-08: Clarion has no GNOT/USD feed on Onyx. Plan: the team runs Clarion's 3 attesters posting the real market price via a scheduled bot; disclosed in README. Imara's live instance reads Clarion only; no admin price.

2026-12-08: Conservative contract interpretations pending PRD clarification are recorded in
[QUESTIONS.md](QUESTIONS.md). Q1 prioritizes INV-1: burn the liquidation reserve instead of
creating unbacked IMD after deleting debt. Q2 stops a redemption before a dust-producing partial
when its budget cannot cover a full close. Q3 retains empty-SP redemption fees as dust. Q4 shows
no invented savings APY. Q5 rejects arithmetic outside the checked integer domain. These are
explicit local implementation choices, not approval to deploy or a claim that Q1's specified IMD
liquidator payout has been implemented.

2026-12-08: Final arithmetic review widened the SP reward sum to 128 bits and payout
intermediates to 192 bits so valid low oracle prices work. SP additions enforce refreshed
principal <= P to bound each snapshot's rounding exposure to one base unit per product/sum
operation; claims and withdrawals remain available. This explicit conservative numeric-domain
choice is tracked in Q5. Savings virtual additions use checked uint64 arithmetic even when the
underlying signed balance is at its maximum.

2026-12-08: The demo generator also renames package clauses to `demo`, as required by Gno's
package/path validation (Q6). Only generated metadata differs; protocol logic stays shared.


2026-12-08 — M4.1 answers (user approved; supersedes the pending Q1–Q6 interpretations above):

- Q1: Liquity rule. The SP burns the full trove debt, including the 2 IMD reserve.
  Transfer the existing reserve IMD to the liquidator, plus 0.5% of trove collateral in GNOT.
  Do not burn the reserve again. Supply and aggregate debt both fall by the full debt (INV-1).
- Q2: Accept the budget-safe redemption rule: stop before a partial redemption creating dust
  unless the remaining budget covers all net debt. Burn the reserve on full redemption.
- Q3: Empty-SP redemption fees remain in custody as `UnallocatedRedemptionFees` (ugnot),
  separately accounted and visible on `:params`; future SP depositors cannot claim them.
- Q4: Savings shows the virtual-offset share price, cumulative borrow fees minted to savers,
  and the simple realised annualised rate since launch from share-price change over blocks.
  Label it "realised, not a promise". Below 22,600 elapsed blocks show "not enough history".
  Use 22,600 estimated blocks/day (8,249,000/year), based on the measured Onyx interval;
  state this assumption, not a wall-clock guarantee. Launch price is 1 IMD/share.
  Deposits, withdrawals and donations affect share price; donations are excluded from total fees.
- Q5: Accept the checked fixed-width domain and per-account SP precision cap; document
  the enforced bounds in PRD §3. Overflow fails closed, with no approximation or wraparound.
- Q6: Accept mechanical package-clause renaming to `demo` in generated demo sources;
  the realm logic remains shared.

2026-12-09 — M5 attester operations (user authorised funding and first real submissions):

- Send 20 GNOT from imara-attester-1 to each of keys 2 and 3 on Onyx; show commands first.
  Stake 10 GNOT from each. Clarion v3 has no separate Register API: Stake creates the
  attester and Submit associates it with GNOT/USD.
- Public sources: CoinGecko and CoinMarketCap, both verified as Gno.land/GNOT; Kraken
  is an additional provider when its API answers freshly. Kraken/KuCoin DNS failures
  remain evidence, never synthetic quotes or a reason to accept fewer than two sources.
- Every bot run fetches anew. Source timestamps must be within 300 seconds (30 seconds
  future tolerance). All accepted quotes must differ by no more than 3% of the lower
  price. Median uses Decimal; convert to 8 decimals by flooring. Quotes stay in memory
  for at most 120 seconds; no saved-price input or automatic transaction retry.
- Run every 15 minutes with a pinned gnokey source build. Restore three mnemonic Secrets
  only into a new temporary keybase; remove it on success, failure or cancellation.
  No remote workflow activation or M6 deployment before the requested Secrets stop.

2026-12-09 — Revised deployment scope: user requests DEMO only with T01–T05 proofs and
GitHub push. Do not deploy the live realm; it is withheld for a separate code review.
Price-source audit passed the user's 5% CoinGecko comparison guard. GitHub access was
resolved through the configured Git credential helper. The first hosted run showed that
the declared Actions Secrets were absent; populate only the three already-authorized
testnet mnemonic Secrets using GitHub public-key encryption, preserve the failed run,
and verify the rerun. No mnemonic values are recorded in the repository.

2026-12-09 — R0 gas runway (funding awaits user confirmation): real Submit gas used
12,920,788 / 12,940,564 / 13,713,643. At gas-wanted 20M, 19,999ugnot rejected,
20,000ugnot accepted; use 25,000ugnot (25% fee margin). Storage is additional:
512,200 / 512,800 / 512,200ugnot. Budget 600,000ugnot storage per call; no assumed
refund. Manual runs until December 17; scheduled every 30 minutes in the UTC
half-open window [2026-12-17, 2026-12-22), then manual again. Bot refuses any
attester below three days of total budget (90 GNOT). User prohibits transfers until
confirming the revised plan and requires imara-dev to retain 100 GNOT. R0's code
and measured fee boundary are complete; runway funding remains pending, not claimed.
Evidence: evidence/review/R0. This supersedes the earlier 15-minute decision.

2026-12-09 — R1: promote redistribution into required scope. Liquidations offset min(SP,
full debt), allocate remaining collateral proportionally after bonus, then distribute the
rest through L_GNOT/L_IMD per normalized stake with per-owner snapshots. Aggregate totals
include unapplied rewards; all mutations and getters use effective balances. Final survivor
receives rounding dust on touch. No recipient exists for a final underfunded liquidation,
so it still fails closed. Snapshot total stakes and collateral after each liquidation;
new stakes use collateral * stake snapshot / collateral snapshot. Fixed-point remainders
remain assigned to the redistribution pool, preserving exact supply and native custody.

2026-12-09 — R2: remove the refreshed SP deposit <= P cap. There is no concrete
overflow: checked 128-bit sums / 192-bit payout products already support the signed
amount domain; compounded principal remains rounded down. Amount and aggregate caps
stay MaxInt64. Regression deposits more than P after a real scale change and withdraws
it, checking balances and custody. Supersedes Q5's account precision cap.

2026-12-09 — R3: redemption skips every trove below MCR (150%), including the
100–150% band. Refuse the whole call with ERR_TCR_BELOW_MCR when aggregate TCR
is below MCR. Both checks include pending redistribution; exact MCR remains eligible.

2026-12-09 — R4: NativeCustody reports bank/assigned with zero dust during a deficit;
the dashboard displays CUSTODY MISMATCH and the exact deficit instead of reverting.
Display ICR/TCR uses checked math with an explicit unavailable value on overflow.
No unsigned deficit wraparound or state change during Render.

2026-12-09 — R5: trove page compares IMD needed to close (effective debt minus
reserve) with that owner's actual IMD balance, plus a nonnegative shortfall. This
includes pending redistribution, does not use the viewer's balance, and shows zero
for an address with no trove. Tests cover pending debt and the borrowing-fee gap.

2026-12-09 — R0 follow-up and deployment preparation: 500 GNOT faucet top-up to
imara-dev would cover 250 GNOT per attester (five days spend, up to 16 manual runs,
and three-day tail reserve) while retaining >100 GNOT in imara-dev. Commands are a
proposal in evidence/review/R0/funding-plan.sh, not executed. Live minimum collateral
at the observed real price is about 479 GNOT and is a separate need. User explicitly
pauses funding; continue local fixes only. Rebuild immutable replacement as demo2 and
isolate its proof evidence; retain all old deployment and failed-run evidence.

The first demo2 combined check exposed a test assumption hard-coded to /demo.IMD.
Registry tests now assert the actual current realm path + .IMD, read inside a test-only crossing helper, preserving the no-sequence
invariant for any immutable version path. Failed validation remains in review/final/tests.log.
The first retry used the test caller’s mutable realm context after SetRealm; that
failed too and is retained in tests-retry.log. The crossing helper resolves the package
identity inside the realm, so changing the simulated user cannot change the expectation.

2026-12-09 — Deployment funding priority (user authorized): target 150 GNOT per
attester, retain at least 100 GNOT in imara-dev after deployments. Deploy/prove demo2
and live first; fund attesters with remaining liquid funds and report exact shortfall.
300 GNOT faucet claim confirmed; second claim refused by faucet. Three-day runway
remains a loud failed workflow, but low balances that cover one call submit and verify
fresh prices before the nonzero exit. This preserves feed availability with a 150 GNOT
starting budget. No-source, invalid-price, key/stake/chain and single-call funding
failures still stop before submission. Fixed target replaces earlier 250 GNOT proposal.

User clarification: warning threshold is ONE day (30 GNOT budget), not three.
Low runway never blocks a funded price submission: submit, verify, then exit nonzero.
Only the individual key unable to pay its gas/actual storage cost is skipped; other
funded keys continue. Cap each transaction's storage allowance to that key's available
balance minus gas, instead of requiring the conservative 625,000ugnot estimate.
Unexpected or unknown transaction outcomes still stop without automatic retry.

Deployment/proof and funding result: both realms activated, demo2 T01–T05 and live
T01 verified; final imara-dev reserve exactly 100 GNOT. Distributed remaining 5.5713
GNOT after 0.075 transfer fees to equalize attesters at 9.155834 / 9.155833 / 9.155833.
Shortfall to the user’s 150-each target is 422.532500 GNOT, excluding future transfer
fees. Old demo collateral recovery and attester-1 capital transfer enabled the live
500 GNOT position. Details and actual hashes: evidence/R0-funding-final.md. Confirmed
funding errors (including included failures) skip only that key, without reattempting it.

2026-12-09 — R6 (user requested): v2 uses minimum net debt 2,000,000 micro-IMD
and liquidation reserve 500,000 micro-IMD. At the observed market price, one
300 GNOT faucet claim covers a 2 IMD borrow at roughly 200% ICR plus fees.
v1 remains the first immutable deployment with its 500 GNOT / 10 IMD requested
trove (12.05 IMD debt); its 10 IMD minimum and 2 IMD reserve made a single
faucet claim insufficient. v2 replaces it for the judge path, without migrating
or deleting the historical trove. v1 sources are retained; v2 is canonical for
new builds and demo3 is generated from it. Earlier reserve figures describe v1.

Funding priority: v2 and demo3 deploys, fresh Clarion-priced small v2 trove,
demo3 T01–T05, then attesters. Retain >=20 GNOT in imara-dev. The revised
feed window is [2026-12-17 12:00 UTC, 2026-12-22 00:00 UTC), every 30 minutes,
manual otherwise: 216 submissions/key at 0.625 GNOT = 135 GNOT/key (405 total),
excluding manual runs and future transfer fees. Final liquid balances determine
the shortfall; user will top up daily before December 17.

R6 deployment result: both v2/demo3 activated; live v2 open and demo3 T01–T05
verified, including actual 900-block expiry. v2 holds 133.633646 GNOT for a
2 IMD requested borrow; v1 and its 500 GNOT trove remain unchanged. Native
funding left dev at 20 GNOT and equalized attesters before a successful hosted
manual refresh. After that run their liquid balances are 43.562418 / 43.562418 /
43.360918 GNOT; shortfall to the revised 135/key budget is 274.514246 GNOT,
excluding future manual runs and funding fees. See evidence/M6-demo3.md,
evidence/T01-live-v2.md and evidence/R0-funding-final.md.


2026-12-11 — User-authorized early Onyx attestation and shorter fallback:
start now (approval recorded at 21:47 UTC), post every 45 minutes, and stop initiating
submissions at 2026-12-16 13:00 UTC. Pause until the reduced fallback window,
[2026-12-17 12:00 UTC, 2026-12-19 00:00 UTC), covering December 17–18; retain the
previous fallback start hour. No manual-dispatch bypass outside those windows.
Final judging is now a mainnet target per the user's update; this task funds and
runs only the existing Onyx attesters and does not deploy or transact on mainnet.

Use the existing market-only bot, fresh median from at least two independent
providers, maximum 3% spread, no cached or manually entered prices. Actual Clarion
params are 900 fresh blocks and quorum three. At the initial check, 900 blocks
spanned 54m06s, leaving 9m06s over the requested cadence. GitHub timers remain
best effort: no promise of uninterrupted freshness through queue/network outages.
Use proper 45-minute UTC cron slots (not */45, which alternates 45/15 minutes)
and enforce the pause before each submission as well as in the workflow gate.

Budget: 32 calls/day/key, 25,000ugnot gas + at most 600,000ugnot storage per call:
20 GNOT/day/key, 60 total. Enforce that storage cap rather than the previous
10-GNOT maximum, still capped to the key's balance after gas. One-day warning is
20 GNOT/key. Fund up to 149 primary rounds + 48 fallback rounds + 32 buffer rounds:
143.125 GNOT per attester. This is a conservative bound that includes the initial
round outside the fixed cron slots. Dev balance checked at 620 GNOT; attesters at
43.562418 / 43.562418 / 43.360918. Displayed transfers are 99.562582 / 99.562582 /
99.764082 GNOT from imara-dev, with three 0.025 GNOT fees, leaving 321.035754 GNOT
in dev. User authorized necessary funding; commands and amounts were shown before
execution. Existing protocol collateral and Clarion stakes are untouched.

2026-12-11 — Additional user-directed transfer during attester setup:
100 GNOT from imara-dev to g18m7y7a9kdq08k07pcv9jfa7p8s24jk4ha54yrf,
plus 0.025 GNOT fee; command and amount displayed first. Confirmed at height
1791557 with hash rCI4uCpDk5A/4+giHZB/tIvqCguzxrCdO/QxyVs4Aj0=.
This changes the projected dev balance after attester funding to 221.010754 GNOT;
attester targets and approved testnet windows remain as above. Initial unknown
outcome and the pre-retry on-chain reconciliation are retained in evidence.

2026-12-11 — First early hosted run 48885455009 refused during RPC preflight
with a read timeout, before any submission. Retain that failure. Retry read-only
RPC requests up to three times with 1s/2s backoff; fetch status, parameters and
the three attester records concurrently. Validate every result before signing.
Provider quote rules and transaction broadcasting are unchanged: no retry of an
unknown broadcast, and every new round must collect a new market quorum.

2026-12-11 — User-requested fresh-account and reload fixes (web only): reproduce
with the newly funded g18m7y7a9kdq08k07pcv9jfa7p8s24jk4ha54yrf address.
Direct Demo3 reads confirm 100 GNOT, BalanceOf=0 and GetTrove={0,0}; params
parse normally. Multiple other account reads time out intermittently. The UI's
all-or-nothing account Promise.all discards good fields on any failure. Preserve
each field independently, keep unavailable fields unknown, and show exact failed
reads in small details. Open validation depends on fresh price, params and native
balance; optional SP/savings/IMD reads do not disable it. Isolate oracle health
from aggregate dashboard reads and bound browser RPC concurrency.

Persist instance (URL first, then localStorage), page drafts and the connection
flag/address only, with storage exceptions handled. Silent restore calls only
GetAccount after up to 3s injection wait; matching Onyx address required. No
popup or error on failed restore; disconnect clears it. Clear the relevant form
only after confirmed successful transaction and a subsequent observed block,
then refresh every chain read. No keys or signing approvals are persisted.

2026-12-11 — The third early attester run passes RPC preflight but refuses fresh
CoinGecko/CMC spread above 3%; retain the refusal and do not loosen that guard.
After a successful round, remove the ephemeral keybase first, then automatically
verify the public Live Vercel page and capture desktop/mobile screenshots. Upload
the read-only proof as a seven-day Actions artifact; no browser wallet or signing
capability is involved. This records the requested price proof even if the first
acceptable market batch occurs after this interactive session.

2026-12-12 — Deployed read-only verification exposed sustained browser RPC
timeouts and cancellation by the 60-second refresh while queued retries were
still running. Do not restart a snapshot until its reads settle. Retain a read
slot across its retries so optional work cannot displace the essential reads.
Use fixed same-origin Vercel rewrites for status, abci_query and tx, with no-store
headers, to the existing Onyx RPC; mirror them in Vite development/preview.
No broadcast endpoint, key, credential, fabricated response or alternative chain
is introduced. Adena networkInfo remains the canonical Onyx RPC. Preserve the
failed deployed screenshot/trace and verify the corrected deployment again.

2026-12-12 — User approval: refresh DemoFeed now at the explicitly labelled $1
Demo price and automate its refresh during the same approved Onyx windows.
Replace the old whole-batch pairwise price guard with the requested median rule:
attempt at least three independent GNOT market providers concurrently, discard
stale/unavailable sources, take their median, drop quotes more than 3% from it,
then require at least two distinct remaining sources within 3% of the published
median. Log all quotes, failures and dropped sources. Never accept a single
source, stored price or a hand-entered Clarion price. A provider outage may leave
two agreeing fresh providers. CryptoCompare currently returns HTTP 401 without
a subscription; do not fabricate a quote or treat GNO (Gnosis) as GNOT.

The requested 15–20 minute scheduling-delay allowance supersedes the 45-minute
cadence: use 30 minutes (48 rounds/day/key, maximum 30 GNOT/day/key at the
existing 0.625 GNOT cap). Keep the December 16 13:00 UTC cutoff and December
17–18 fallback unchanged. GitHub scheduling remains best effort; record actual
scheduled starts rather than treating a configured cron as executed evidence.
Recalculate funding before moving funds. Demo failure must not prevent the
market round, and market refusal must not prevent an approved Demo refresh.

2026-12-12 — MN0: mainnet is now required by the hackathon per the user.
Authorize public READS and a written reality check/design only, recorded in
MAINNET.md. Mainnet gnoland-1 / https://rpc.gno.land:443; future deployer is
imara-dev, g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh. Every mainnet broadcast
requires showing its exact command, gas and maximum storage deposit and then
waiting for the user's explicit yes. No mainnet broadcast, oracle implementation
or protocol build is authorized by MN0. Existing Onyx deployments remain as-is.
The proposed mainnet 2-of-3 oracle needs a separately reviewed mainnet quorum
configuration: existing v2 requires three, so an import change alone cannot make
a two-attester result acceptable. Do not misreport two samples as three.

2026-12-12 — Hosted run 48928185276 failed before prices/submissions because the
remaining CLI bank-balance read timed out after25s. Use the bot's existing
three-attempt read-only RPC path for all three balances, concurrently, decoding
the actual bank coin string; do not change broadcast retry policy. Keep the
failed hosted log. Demo refresh subsequently confirmed at 1797550: gas 4053697,
0.025 GNOT balance delta, no net storage charge. Try a cheaper limit in simulation
only before lowering its fee/deposit cap; no mainnet transaction is involved.

2026-12-12 — Demo cost measurement:0.025 GNOT total, zero net deposit at
height 1797550. Keep 20M gas/25000ugnot fee, lower its maximum deposit to10000ugnot
(100 bytes growth headroom) for a0.035 GNOT cap/refresh and1.68 GNOT/day ceiling
at 48 calls. Observed no-growth daily gas cost is1.2 GNOT. A6M-gas/7500ugnot-fee
simulation timed out; do not represent it as validated or enable that lower fee.

2026-12-12 — User explicitly refuses imara-dev in GitHub, including encrypted
exports. Never export/upload its key material. Remove the disabled Demo dev-key
CI hook/runner; no such Secret was configured. Refresh Demo locally now, with
command and maximum0.035 GNOT cost displayed first. Propose costs/timing for a
local timer, a new demo-only feeder identity, or a longer-lived Demo replacement
in DEMO_FRESHNESS.md; no new realm or deployment until approval.

2026-12-12 — Local market round 4255434 timed out. Later reconciliation finds
all three balances unchanged 143.125, empty submissions, and a complete mempool
with no Clarion call; the attempt did not land. Preserve that evidence. Allow
90s for the CLI subprocess so its own60s read timeout can return diagnostics;
this is not a broadcast retry and all quote-age/cutoff checks remain in force.

2026-12-12 — Hosted run 48929591121 passes retried preflight and fresh market
consensus, then times out inside the CLI's vm simulation before broadcasting.
Use explicit-skip simulation for the existing tested Onyx Submit call only,
retaining20M gas,0.025 GNOT fee,0.6 GNOT deposit cap, stake/balance/window/fresh-
quote checks and no unknown-broadcast retry. This avoids the redundant slow VM
simulation and consensus-limit read. Log each exact submission command/caps
before signing. Mainnet approval policy and Demo local-only signing are unchanged.

2026-12-12 — User selects existing Demo3 with a local systemd --user timer,
Persistent=true, per-run file logs and clear failures. No cron and no deployer
key in CI. Use a 20-minute UTC cadence: one missed slot leaves a 40-minute gap
within the observed 54-minute freshness window. Measured no-growth cost is
1.8 GNOT/day, capped at 2.52/day (0.025 gas + 0.01 storage, 72 calls/day).
Gate both timer dates and script signing by the approved primary/fallback
windows. Use the tested fixed-$1 Demo setter only; no Clarion calls. No automatic
retry of an unknown broadcast: retain its intent and reconcile read-only first.
Refresh once on installation, then enable the timer. Longer-lived Demo is
explicitly deferred until after mainnet if time and funds remain.

2026-12-12 — User reports successful native Adena signing from the fresh address
on Demo3. Verify supplied OpenTrove hash and discover other address transactions
via the official Onyx indexer, checking actual callers/message fields and chain
inclusion rather than accepting unfiltered indexer results. Fix the IMD read from
its observed failure; never substitute Adena's cached number for an on-chain read.
Add an action/amount/hash receipt, copy/explorer controls, and bounded local recent
activity scoped to the connected address and Onyx. Persist only public metadata;
retain hashes on failed transactions. RPC confirmation must account for Onyx's
disabled native tx index, using verified indexer inclusion when needed.


2026-12-12 — User authorizes a separate Cloudflare Worker imara-attester-trigger
using the existing authenticated account only. No other Cloudflare project is
modified. Cron7,27,47 UTC dispatches only DrApkFile/Imara attester.yml main;
Cloudflare holds a repo-only Actions-write PAT entered privately by the user,
never attester keys. A separate local-only token protects manual HTTP testing.
Local systemd backup12,32,52 dispatches the same GitHub workflow using existing
gh auth; no local signing. It skips dispatch when that round already succeeded
or is running. GitHub schedule17,37,57 is the third fallback. Preserve all
primary/fallback windows at every layer. Each signer skips chain posting only
when its own on-chain sample is less than450 blocks old and the fresh market
median moved strictly less than0.5%; otherwise submit the guarded real market
median. Verify available quorum even when samples are skipped, without requiring
skipped samples to equal a newly rounded median. Log per-key reasons and actual
spend. All216 daily trigger opportunities could post on sufficient price moves;
conservative maximum135 GNOT/key/day,405 total, not a promised expenditure.
Prove one manual Worker invocation, three consecutive Cloudflare cron dispatches
and one hour of actual Vercel Live freshness before claiming the fix verified.

2026-12-12 — MN1 is authorized after trigger verification: implement/test the
MAINNET.md minimal oracle and generated mainnet v2 variant, create three new
mainnet attester identities locally with private backups outside the repository,
rehearse under new Onyx-only paths with separate throwaway attester identities,
measure all deploy/operation gas and storage, add a hidden-until-live mainnet web
network and write MAINNET_RUNBOOK.md. Same v2 logic except oracle import, quorum2
and labels. No mainnet broadcast; each future mainnet transaction still requires
exact command/gas/max deposit and a subsequent explicit yes. Mainnet attester
secrets stay local and out of GitHub during MN1.

2026-12-12 — MN1 implementation details under the approved minimal-oracle design:
The oracle uses its own closed error set (NOT_USER_CALL, BAD_SEND, NOT_ATTESTER,
BAD_SYMBOL, BAD_PRICE, BAD_HEIGHT, each prefixed ERR_). Protocol error codes and
Onyx protocol behavior stay unchanged. A scalar GetAttestation getter supports
per-signer heartbeat decisions without exporting mutable storage. Render reports
price/quorum without storing history. The mainnet web option checks gnoland-1
and exact live package metadata for mathx, oracle and protocol before enabling;
an inert or absent package keeps it hidden. Rehearsal uses separate Onyx paths
and separate keys. Lower deployment fee/storage caps are permitted on the fixed
Onyx-only deploy script, bounded by its previous defaults; each command is shown
before broadcast. Mainnet remains read-only pending separate exact-command approval.

2026-12-13: User-authorized IMD payments kit is a separate pure package and an
example tip-jar realm on new Onyx-only paths. Existing protocol/math/oracle
packages, mainnet paths and MAINNET_RUNBOOK.md remain unchanged. Requests are
immutable value objects; settlement checks the exact Live IMD token identity,
uses the importing realm's allowance and derives the payer from its verified
immediate caller. Expiry is an exclusive chain-height bound. The consumer owns
request IDs and one-time/cancellation state; no ledger, teller, mutable tree or
callbacks are exposed. The tip jar records one-time checkout and transfers
straight to its fixed payee. New package/example error codes are isolated from
Imara's protocol error set. See gno/p/imara/payments/README.md.

2026-12-13: User-authorized judging transparency and operations update. Add design
tradeoffs, private GitHub vulnerability reporting and chain-derived cumulative
Usage metrics without editing protocol code. Onyx market attesters run without
a gap through the exclusive cutoff 2026-12-22 00:00 UTC. Preserve Demo's separately
approved local refresh windows. Cloudflare and GitHub remain laptop-independent;
funding sufficiency and PAT lifetime must be checked, not assumed. Prepare a
separate disabled mainnet trigger/workflow with three mainnet-only Secrets and
quorum two; no mainnet signing/broadcast is authorized by this task. Future
mainnet execution still needs reviewed exact commands, gas/max deposit and typed
yes. The immutable fixed-attester oracle has no membership setter. Independent
Clarion staking is distinct from a future oracle migration. Dynamic fees and
recovery mode refer to a future product revision, not changes to deployed v2.

2026-12-13: User authorizes restoring the local Demo3 feed, reconciling the old
unknown broadcast before any signing, extending Demo continuously to December22
00:00 UTC, and funding all four Onyx feed accounts from faucet/test accounts
using measured 48-hour receipt costs. Commands/amounts precede transfers. No
protocol source or mainnet transaction changes. imara-dev stays local, never CI.
Measure net storage and gas from actual successful/failed receipts, distinguish
observed-rate forecasts from cadence/volatility allowances, and alert on cutoff
funding in the read-only health script. Mainnet v1 membership is fixed;
independent operators join through a future opt-in v2 oracle/protocol upgrade.

2026-12-13 hosted Demo follow-up: user requests laptop-independent Live/Demo
refresh and cutoff funding, with no protocol changes or mainnet transactions.
Keep imara-dev local. Prepare a finite batch of Onyx-only, zero-send, fixed
SetDemoPrice(100000000) signatures locally; store only these bounded signed
transactions in GitHub Secrets. Hosted runners cannot sign arbitrary calls.
Use existing Cloudflare dispatch/GitHub cron and workflow concurrency. Persist
each intent in a GitHub artifact before its single broadcast; reconcile the
last nonce/hash read-only before another submission. Never retry an uncertain
broadcast. Respect the exclusive December22 cutoff and skip fresh Demo posts.
Stop local timers only after the hosted path is ready; retain receipt evidence.

2026-12-13 19:54 UTC: user explicitly pauses this task until funding and a later
OK. Both local timers are stopped/disabled, the dedicated Cloudflare Worker has
no cron schedules, and attester.yml is disabled_manually. Temporary task
processes are stopped. Preserve uncommitted work; do not resume signing, hosted
triggers, transfers, deployment or pushing until the user explicitly continues.
The offline batch finished and its two bounded signed-call Secrets were uploaded
before pause; no private wallet key was uploaded, no hosted Demo post occurred,
and no new funding transfer was made in this follow-up.

2026-12-13 clarification: user meant pause local work/processes, not hosted
feeds. Restored and verified the existing Cloudflare cron 7,27,47 and enabled
attester.yml (active). These existing hosted operations remain authorized.
Local task processes/timers and unfinished development/funding remain paused
until the user resumes. This supersedes the preceding hosted-pause instruction.

2026-12-13 22:02 UTC: user confirms funding and explicitly resumes the task.
Verified dev Onyx bank balance340.700254 GNOT. Keep hosted feeds active and local
timers stopped; complete refreshed cutoff funding and the hosted Demo proof.

2026-12-13 hosted cadence: Demo skips below300 blocks rather than the Live
signers'450. At the measured block rate this keeps normal paid Demo refreshes
near20 minutes, skips the10-minute fallback duplicate, and leaves margin for a
late external run. Keep the existing72/day Demo funding forecast and20% reserve.
Live's authorized450-block heartbeat and real-market rules are unchanged.

2026-12-13 22:30 UTC: hosted handover verified with two included Demo calls,
including the Cloudflare-scheduled22:27 round, and three real-market Clarion
posts from that hosted round. Local timers/services remain inactive/disabled;
Cloudflare cron and GitHub workflow remain active. health.py exits0 with all
four accounts covering the cutoff forecast plus20% reserve. imara-dev stayed
local; only the bounded Demo signatures entered GitHub Secrets. No protocol
changes or mainnet transactions. See evidence/hosted-feeds-20261213/README.md.

2026-12-14: user authorizes a Demo signature-capacity audit and local-only
replenishment if needed, plus read-only dev-buffer/top-up advice in health.py.
Cover every remaining Cloudflare and GitHub trigger slot plus20% signature
reserve, separately from the normal72/day paid-post funding forecast. Receiving
GNOT does not consume the recipient's nonce; outgoing Onyx calls do consume
signature slots. Keep the exclusive December22 cutoff and fixed Demo payload.
The user will add the buffer later; do not count that credit before it lands.
Health advice protects Demo's buffered budget plus the existing20 GNOT operating
reserve, names at-risk Live accounts and shows review-only commands. No transfer,
protocol change or mainnet transaction is authorized by this follow-up.

2026-12-14 00:51 UTC audit: renewed1536 fixed Onyx Demo signatures locally,
verified every document, and uploaded them to unused slots3–6 without changing
old slots1–2. Current nonce154 leaves1535 active signatures, against1147 hosted
slots or1377 including20% reserve. Expected paid posts574 are reported separately.
Dev balance60.425254 GNOT; no Live top-up needed. Health protects37.22 GNOT for
Demo/operations and identifies Live2 as the smallest reserve margin to watch.
The planned later credit was not counted. No manual fund transfer or protocol/
mainnet change. Evidence: evidence/demo-capacity-20261214/README.md.
