# Oracle operations — December 12, 2026

MN0 is separately recorded in [MAINNET.md](../../briefing/MAINNET.md). All signing
work discussed here is restricted to Onyx. No mainnet transaction was sent.

## Market policy and sources

The user replaced the old whole-batch pairwise-spread refusal with median-based
outlier filtering. Every run attempts CoinGecko, CoinMarketCap and Kraken (three
independent API providers). Validate GNOT identity and quote age ≤300 seconds;
log every returned quote, provider error and dropped outlier. Drop quotes >3%
from the fresh-source median. Recompute the retained median and require at least
two distinct sources within 3% of that final median. Refuse fewer than two or a
wide two-way split. No manual Clarion price, saved-price input or single-source
fallback. Providers' underlying markets may overlap.

[Read-only preview](market-preview.log), actual fresh quotes collected:
CoinGecko **$0.04296075**, CoinMarketCap **$0.04218643854311143**. Kraken DNS
failed locally. Retained median **$0.042573594271555715**, floored price **4257359**.
This was a preview, not a submission or a promise of the next batch's price.
CryptoCompare public endpoints returned HTTP 401; its current paid access was
not assumed available. CoinGecko's ticker discovery listed KuCoin GNOT/USDT,
but direct KuCoin API DNS failed locally. No USDT=USD price was invented.

## Schedule and funding

Approved primary stop: **December 16 13:00 UTC**. Fallback:
**December 17 12:00 UTC–December 19 00:00 UTC**, covering December 17–18 only.
Use `0,30 * * * *`, 48 rounds/day, instead of 45 minutes. The measured 900-block
window was 54m06s, allowing a 20-minute delay plus roughly four minutes execution.
GitHub timers can still delay/drop runs; configuring cron is not proof it ran.
Every restored key and each broadcast is gated by the approved windows.

Maximum Clarion cost remains **0.625 GNOT/call** (0.025 gas + 0.6 storage),
**30 GNOT/day/key, 90 total/day**. Previously queried attester balances were
**143.125 GNOT each**, about **4.77 days** at this cap. At 03:55 UTC, remaining
primary rounds plus one immediate round = 211; fallback = 72; reserve = 48.
Target **206.875 GNOT/key**; shortfall **63.75 each, 191.25 total**, plus transfer
fees. These calculations use last verified balances and must be refreshed before
transferring. No new funding transfer has been performed in this task. The
primary window alone fits the last verified attester balances; the complete
fallback/reserve needs more. [Calculation](funding-projection.json).

Demo local refresh commands were shown before execution. Both initial attempts
failed before broadcast and are preserved. The next confirmed $1 refresh landed
at **1797550**, gas 4,053,697, hash
`sZk5k/xQ+mAr0BzV3OSO1fsVrUt451ATAJ9HgwUUFYg=`.
Dev balance 221.010754 →220.985754: **0.025 GNOT total, zero net storage**.
The user's later local refresh landed at **1797732**, gas 4,053,687, hash
`kWnE+W/Y+xwJ0Ccf2+OIzqhCLyToQcDyzmpYsjX75Gg=`.
[Initial success](demo-refresh-confirmed-attempt.json),
[user-directed success](demo-local-user-refresh.json),
[bank delta](demo-balance-after.json).

Keep 20M gas/0.025 GNOT fee; use0.01 GNOT storage cap (100 bytes headroom), maximum
**0.035 GNOT/refresh**, **1.68 GNOT/day** at 48 calls. Measured no-growth gas cost is
**1.2 GNOT/day**. The6M-gas cheaper simulation timed out: no lower fee is validated.

**imara-dev must never enter GitHub.** No export/upload/Secret was created. The
previous disabled CI-key proposal was removed after the user's explicit decision.
Demo refresh stays local. The user selected the20-minute systemd timer; new
feeder/longer-window options remain deferred proposals in
[DEMO_FRESHNESS.md](../../briefing/DEMO_FRESHNESS.md); no replacement deployment.

Hosted dispatch[48928185276](https://github.com/DrApkFile/Imara/actions/runs/48928185276)
failed before source collection/submission: CLI `bank/balances/<attester1>` read
timed out after25s. The remaining bank reads now use parallel, retried read-only
RPC calls rather than three sequential CLI requests. The retained[hosted log](dispatch.log)
records the failure; it is not a successful market post.

A local fresh market batch collected CG 0.04297955 and CMC 0.04212914457662991,
Kraken DNS failure; median 0.042554347288314955, floor 4255434. Its first CLI call
timed out. Later[reconciliation](local-round-reconciliation.json) finds all
three balances unchanged, empty submissions and a complete mempool containing
no Clarion transaction: no post landed. No automatic unknown-outcome retry.

## Validation

- Python safeguards: **43 passed** ([output](python-tests-final.log)), including a
  dropped outlier, split refusal, source outage, cutoff, bank response decoding, parallel native balances, secret redaction
  and ephemeral attester cleanup. The removed dev-key CI proposal had four
  additional tests; its earlier46-test output is preserved as historical evidence.
- Gno: **243 passed** ([output](gno-tests-final.log)); no contract changes.
- Web: lint/build passed, **166 unit tests passed** ([lint](web-lint.log),
  [build](web-build.log), [tests](web-tests.log)). Web change updates cadence copy.

Hosted dispatch and Live proof are now confirmed below. Cron timing remains a
separate observation; a successful manual dispatch does not prove a scheduled run.

## Subsequent diagnosis

Hosted[48929591121](https://github.com/DrApkFile/Imara/actions/runs/48929591121)
passes parallel retried balances/stakes and market consensus. CG 0.0429696,
CMC 0.042138620922453233; Kraken0.04418 is logged but excluded as stale.
Median0.0425541104612266165, floor 4255411. The CLI then times out in the
**vm simulation**, before broadcast. No post landed from this attempt.
[Full retained log](dispatch-balance-fix.log).

Use explicit `-simulate skip` only for this tested Onyx Submit, with unchanged
20M gas and strict0.025 GNOT gas/0.6 GNOT storage caps. Preflight, quote identity/
freshness/median checks and no unknown-broadcast retries remain. Every exact
command/cap is emitted before signing. The workflow requests only the three
attester Secrets; a regression test enforces the absence of deployer credentials.

Vercel Demo now shows available $1 at 1797732. Public isolated-browser captures:
[desktop](demo-vercel/demo-price-vercel-system-desktop.png),
[mobile](demo-vercel/demo-price-vercel-system-mobile.png),
[observed UI/RPC record](demo-vercel/verification.json).
The price proof does not claim optional dashboard reads had all settled.

## Confirmed market posts and public Live proof

The simulation-skip bot posted **three actual market submissions locally** at
1797966/1797968/1797969. CG $0.04296064 and CMC $0.042147968766843916 produce
median 0.042554304383421958, floor 4255430. Kraken DNS failed and supplied no
accepted quote. Total **1.2104 GNOT**. Readback:price 4255430, count 3, available=true.

Then[hosted run 48930766347](https://github.com/DrApkFile/Imara/actions/runs/48930766347)
**passed**, including three real posts, temporary-key cleanup and Vercel Live
verification. Requested/started **04:26:55 UTC**, attester job04:27:06–04:28:23.
CG $0.04296215, CMC $0.042147968766843916; Kraken $0.04418 was logged and excluded
as stale. Median0.042555059383421958, floor**4255505**. Posts landed at
1798004/1798005/1798006 for **1.6128 GNOT**. Readback:3 fresh, available=true.
No outlier was dropped in these two accepted batches; the actual exclusion was
Kraken's failure/staleness. Outlier behavior is exercised by deterministic tests.

**Six market posts:2.8232 GNOT. Two local Demo refreshes:0.05 GNOT.
Total actually spent in this task:2.8732 GNOT**, including storage deposits.
No funding transfers and no mainnet broadcasts. All hashes, measured gas,
storage and totals are in[transactions.json](transactions.json). Final measured
balances: attesters142.2509 /142.2509 /142.05; dev 220.960754 GNOT.
[Bank reads](balances-final.json). The primary stop remains covered at the30/day
per-key ceiling; fallback plus one-day reserve requires additional future funding.

Vercel Live reads **$0.04255505**, **3/3 fresh**, no Frozen banner. Local isolated
verification also observed complete collateral/debt/custody/parameters, not just
an available-price label. Hosted evidence was downloaded from the successful
Actions artifact; its JSON also records real RPC reads and no wallet connection.

Screenshot inventory (8 files):

- `live-vercel/live-price-vercel-system-desktop.png`
- `live-vercel/live-price-vercel-borrow-desktop.png`
- `live-vercel/live-price-vercel-borrow-mobile.png`
- `hosted-vercel/live-price-vercel-system-desktop.png`
- `hosted-vercel/live-price-vercel-borrow-desktop.png`
- `hosted-vercel/live-price-vercel-borrow-mobile.png`
- `demo-vercel/demo-price-vercel-system-desktop.png`
- `demo-vercel/demo-price-vercel-system-mobile.png`

Public proof records:[local](live-vercel/vercel-live-price.json),
[hosted](hosted-vercel/vercel-live-price.json). Full hosted logs/step times:
[log](dispatch-success.log),[run](dispatch-success.json).

## Scheduled start observation

The new30-minute cron was published before04:00 UTC; subsequent workflow edits
were complete before04:30 UTC. Both are nominal slots, not observed starts.
[schedule-watch.json](schedule-watch.json) records actual GitHub event types and
UTC observations. **Only event=schedule establishes cron execution.** The bounded
read-only watcher was interrupted at04:43:50 UTC; its recorded observations end
there. It did not broadcast, create timers, export keys or dispatch workflows.
Actual scheduled start is **—** until an event is observed; do not substitute
04:26:55, which was a manual dispatch. GitHub timers are best effort; the shorter
cadence adds the requested15–20 minute delay margin but does not fix dropped runs.


## Approved local systemd Demo3 timer — recovered and verified

The user selected existing Demo3, a local systemd user timer, Persistent=true,
every20 minutes. No cron, new realm, new feeder key or deployer CI secret.
Max0.035 GNOT/refresh,72/day:2.52 GNOT/day cap; measured1.8/day at unchanged
storage. The timer and signing script gate the original primary/fallback windows.
A missed slot leaves40 minutes against the observed54-minute freshness window;
the chain's900-block test remains authoritative.

Initial runs failed at RPC status/account reads, before broadcasting. The
initial invalid quoted WorkingDirectory unit is retained as a failed validation;
the corrected installed units validate successfully. After RPC recovered,
manual06:19 and scheduled06:20 runs landed at1799866/1799875 with fixed-$1 price,
4,053,687 gas and0.025 GNOT each. The dev bank delta is0.05 with no storage charge.
Fresh DemoFeed on Vercel, with correct user balance, was verified desktop/mobile
in [adena-real/vercel](../adena-real/vercel/). Failed and successful per-run
receipts are in `systemd-runs/`; installed units, status, journal and actual
scheduled service start/finish times are retained in `systemd-*.log`.
Full timer unit and status/list-timers/stop commands:
[DEMO_FRESHNESS.md](../../briefing/DEMO_FRESHNESS.md).

The first six market posts plus four Demo refreshes cost2.9232 GNOT cumulatively,
before any later market recovery round. The market and Demo posts are distinct:
only the Demo realm receives the artificial fixed$1 price.
The revised30-minute funding ceiling is recorded as a dated addition in
[R0-funding-final.md](../R0-funding-final.md); old45-minute totals are historical.


Recovery workflow48940945650 stopped in safeguards before restoring keys or
posting: local-only Demo tests inherited `GITHUB_ACTIONS=true`. The test class
now simulates a local environment only for its mocked local-run scenarios; its
explicit CI-refusal test still sets true and verifies no RPC/key access. All53
Python tests passed both normally and under `GITHUB_ACTIONS=true`. The production
Demo signing guard was not changed. Retained failed run: `dispatch-recovery.*`.


## Recovered market run —48941462231

The corrected safeguards passed all53 tests on GitHub. The market job started
06:25:38 UTC and finished06:27:08; this is workflow_dispatch, not a cron start.
CoinGecko$0.04299805 and CoinMarketCap$0.0414702415723474 were both within3% of
the retained median$0.0422341457861737. Kraken$0.04301 was stale and excluded.
The bot floored the median to4223414, posted all three at1799983/84/85, and read
back `(4223414,3,true)` with all three current submissions. Costs0.3363,0.3363,
0.5378 GNOT =1.2104. Latest balances141.9146,141.9146,141.5122; dev220.910754.

Vercel Live verification passed06:27:02 UTC, real RPC, block1799991, quorum3/3,
900-block window, sample ages6–8 blocks and available$0.04223414. Source/log/tx
records: `dispatch-recovery-fixed.*`, `recovery-posts.json`,
`balances-after-recovery.json`; screenshot proof: `recovery-vercel/`.
Total recorded operations now9 market posts4.0336 +4 Demo posts0.1 =4.1336 GNOT.
The configured30-minute GitHub schedule still has no new observed scheduled
start in `runs-final.json`; no dispatch is relabelled as scheduled execution.

Latest production screenshot inventory:

- `recovery-vercel/live-price-vercel-system-desktop.png`
- `recovery-vercel/live-price-vercel-borrow-desktop.png`
- `recovery-vercel/live-price-vercel-borrow-mobile.png`
- `../adena-real/vercel/vercel-user-balance-desktop.png` (fresh Demo)
- `../adena-real/vercel/vercel-user-balance-mobile.png` (fresh Demo)
- `../adena-real/vercel-frozen/vercel-user-balance-desktop.png` (frozen Demo)
- `../adena-real/vercel-frozen/vercel-user-balance-mobile.png` (frozen Demo)

Gno tests were rerun before the evidence commit:243 passes in
`gno-tests-final-recovery.log`. The web check has182 unit tests and13 UI scenarios
per Chromium/Firefox/WebKit, both locally and against Vercel; logs are in
`../adena-real/`. Mainnet feasibility is separately in `briefing/MAINNET.md`:
read-only balance0, missing Clarion,59.529210-GNOT budget including30% buffer,
rounded to60; no mainnet transaction or protocol/oracle build.


## 09:33 UTC final snapshot after session resume

The local timer ran during the pause:08:00 landed,08:20 timed out and held later
signing. Full-chain/indexer, unchanged-bank and complete-mempool checks found no
included/pending08:20 call; the intent was archived with read-only reconciliation
proof in `demo-pending-reconciled.json`. The approved09:30 refresh landed1803095.
Per-run logs, including all failures and the08:00 receipt, are in `systemd-runs/`.
The timer remains active; current service/status and journal are in
`systemd-resumed-*.log`. Fresh Demo and real wallet balance were verified again
at09:31 in `../adena-real/vercel-resumed/`.

Market workflow48958050836 succeeded, actual job09:30:47–09:32:13 UTC.
CG$0.04445169 and CMC$0.042711629097529326 agree within3% of the median;
Kraken$0.04301 is stale. Posts at1803116/17/18 set4358165. Readback3,true;
Vercel Live proof09:32:09, real RPC, is in `resumed-vercel/`.
New round cost1.2098 GNOT. Cumulative12 market posts5.2434 +6 Demo posts0.15
=5.3934 GNOT, no funding transfers or mainnet writes in these operation rounds.
Latest bank proof: `balances-final-resumed.json`; exact source/tx data:
`resumed-posts.json`, `dispatch-resumed.*`. Market gas observed up to15,123,626,
still under20M. Cron delivery remains unverified/unreliable; manual dispatches
are not scheduled starts. The09:30 planned slot has no observed scheduled event.

Newest screenshot inventory:

- `resumed-vercel/live-price-vercel-system-desktop.png`
- `resumed-vercel/live-price-vercel-borrow-desktop.png`
- `resumed-vercel/live-price-vercel-borrow-mobile.png`
- `../adena-real/vercel-resumed/vercel-user-balance-desktop.png`
- `../adena-real/vercel-resumed/vercel-user-balance-mobile.png`
- `../adena-real/vercel-frozen/vercel-user-balance-desktop.png`
- `../adena-real/vercel-frozen/vercel-user-balance-mobile.png`
