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

Demo refresh command was shown before both local attempts: SetDemoPrice(100000000),
Onyx only, gas 0.025 GNOT at 20M, storage cap 0.6 GNOT, maximum **0.625 GNOT**.
Both attempts failed querying the account, before signing/broadcast; bank balance
remained 221.010754 GNOT. Failed records are retained:
[initial](demo-initial-refresh.json), [retry after reconciliation](demo-refresh-retry.json).
No confirmed Demo transaction or actual overwrite cost is claimed from these.
Current conservative daily Demo cap at 48 refreshes = **30 GNOT/day**, additional
to Clarion's 90. Actual gas/storage must be measured before reducing this cap.
The combined worst-case funding is not covered by the remaining dev balance.

The workflow Demo step is prepared but gated by `IMARA_DEMO_REFRESH_ENABLED`.
Enabling it requires separate approval for imara-dev access through an encrypted
GitHub Secret, because this is now also the required mainnet deployer. That
approval is pending; the key has not been exported or uploaded. The step is
independent of market-quorum failure and only targets the labelled Demo3 realm.
No mainnet endpoint/chain or arbitrary price option exists in this runner.

## Validation

- Python safeguards: **44 passed** ([output](python-tests.log)), including a
  dropped outlier, split refusal, source outage, cutoff, wrong-chain refusal,
  restored-address mismatch, secret redaction and cleanup on unknown Demo result.
- Gno: **243 passed** ([output](gno-tests.log)); no contract changes.
- Web: lint/build passed, **166 unit tests passed** ([lint](web-lint.log),
  [build](web-build.log), [tests](web-tests.log)). Web change updates cadence copy.

Hosted dispatch/post results and actual scheduled-run timing will be appended
after observation. Live Vercel screenshot requires a confirmed fresh quorum;
no successful price proof is claimed before that observation.
