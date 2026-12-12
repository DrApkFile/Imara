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
at **1797550**, gas4,053,697, hash
`sZk5k/xQ+mAr0BzV3OSO1fsVrUt451ATAJ9HgwUUFYg=`.
Dev balance221.010754 →220.985754: **0.025GNOT total, zero net storage**.
The user's later local refresh landed at **1797732**, gas4,053,687, hash
`kWnE+W/Y+xwJ0Ccf2+OIzqhCLyToQcDyzmpYsjX75Gg=`.
[Initial success](demo-refresh-confirmed-attempt.json),
[user-directed success](demo-local-user-refresh.json),
[bank delta](demo-balance-after.json).

Keep20M gas/0.025GNOT fee; use0.01GNOT storage cap (100bytes headroom), maximum
**0.035GNOT/refresh**, **1.68GNOT/day** at48 calls. Measured no-growth gas cost is
**1.2GNOT/day**. The6M-gas cheaper simulation timed out: no lower fee is validated.

**imara-dev must never enter GitHub.** No export/upload/Secret was created. The
previous disabled CI-key proposal was removed after the user's explicit decision.
Demo refresh stays local. New feeder/longer-window options are proposals only in
[DEMO_FRESHNESS.md](../../briefing/DEMO_FRESHNESS.md); no replacement deployment.

Hosted dispatch[48928185276](https://github.com/DrApkFile/Imara/actions/runs/48928185276)
failed before source collection/submission: CLI `bank/balances/<attester1>` read
timed out after25s. The remaining bank reads now use parallel, retried read-only
RPC calls rather than three sequential CLI requests. The retained[hosted log](dispatch.log)
records the failure; it is not a successful market post.

A local fresh market batch collected CG0.04297955 and CMC0.04212914457662991,
Kraken DNS failure; median0.042554347288314955, floor4255434. Its first CLI call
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

Hosted dispatch/post results and actual scheduled-run timing will be appended
after observation. Live Vercel screenshot requires a confirmed fresh quorum;
no successful price proof is claimed before that observation.

## Subsequent diagnosis

Hosted[48929591121](https://github.com/DrApkFile/Imara/actions/runs/48929591121)
passes parallel retried balances/stakes and market consensus. CG0.0429696,
CMC0.042138620922453233; Kraken0.04418 is logged but excluded as stale.
Median0.0425541104612266165, floor4255411. The CLI then times out in the
**vm simulation**, before broadcast. No post landed from this attempt.
[Full retained log](dispatch-balance-fix.log).

Use explicit `-simulate skip` only for this tested Onyx Submit, with unchanged
20M gas and strict0.025GNOT gas/0.6GNOT storage caps. Preflight, quote identity/
freshness/median checks and no unknown-broadcast retries remain. Every exact
command/cap is emitted before signing. The workflow requests only the three
attester Secrets; a regression test enforces the absence of deployer credentials.

Vercel Demo now shows available$1 at1797732. Public isolated-browser captures:
[desktop](demo-vercel/demo-price-vercel-system-desktop.png),
[mobile](demo-vercel/demo-price-vercel-system-mobile.png),
[observed UI/RPC record](demo-vercel/verification.json).
The price proof does not claim optional dashboard reads had all settled.
