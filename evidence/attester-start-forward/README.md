# Early Onyx attester operation — December 11

User-approved schedule: 45-minute cadence through December 16 at 13:00 UTC,
then pause; fallback December 17 at 12:00 through December 19 at 00:00 UTC.
Market median only, at least two distinct fresh sources, maximum 3% spread.
No protocol changes or mainnet operations.

## Funding and validation

`balances-before.json` records the 620-GNOT dev balance and three attester balances
shown to the user. `funding-plan.json` uses 149 primary + 48 fallback + 32 reserve
rounds at a maximum 0.625 GNOT each. The three `*-funding.json` files record the
confirmed transfers and verified balance deltas; `balances-after-funding.json`
shows 143.125 GNOT per attester and 221.010754 GNOT in dev after the additional
user-requested 100 GNOT transfer. Its initial timeout, on-chain reconciliation
and successful retry are retained separately. No uncertain transaction was
repeated without reconciliation.

`freshness-before.json` measures the actual 900-block window at 54m06s. The
requested 45-minute cadence leaves 9m06s at that observed block rate; hosted
schedules can be delayed and are not a guarantee of uninterrupted availability.

Initial verification: 34 attester tests, 243 Gno tests, 146 web tests; lint and
build pass. Read-retry follow-up: 38 attester tests and 243 Gno tests pass.
Raw logs and exact commands/counts are in `verification.json`.

## Retained first attempt and market preview

[Hosted attempt 48885455009](https://github.com/DrApkFile/Imara/actions/runs/48885455009)
passed the window gate and safeguard tests, then refused on an RPC preflight
read timeout before collecting quotes or submitting prices. Cleanup succeeded.
`first-run-status.json` and `first-run-failure.log` retain the public result.
The follow-up adds three attempts with 1s/2s backoff for read-only RPC requests
and fetches status, params and attester records in parallel. Broadcasts retain
no automatic retry after an uncertain outcome.

`market-preview.log` is a fresh read-only preview that refused source spread
above 3%. It submitted nothing; no guard or source was bypassed.

## Subsequent attempts

The second hosted attempt (48886862712) exhausted read-only RPC retries before
posting; `second-run-*` retains its result. The third (48889975572) passed all
preflight checks with 143.125 GNOT per key, then refused fresh CoinGecko/CMC
spread above 3%; Kraken's latest trade was stale. `third-run-*` retains those
quotes, timestamps and refusal. No submission event occurred in these attempts.
The enforced market guard is unchanged. The workflow now captures a public
Vercel price proof after successful submission and after deleting temporary keys;
the seven-day Actions artifact is named `imara-live-price-<run-id>-<attempt>`.

The auxiliary transfer-readback checker encountered RPC timeouts and an initial
hash-format comparison error; these diagnostics are separate from the successful
CLI transfer confirmations and verified bank balance deltas. No funds moved in
those additional read-only checks.

## Latest hosted verification — December 12

[Run 48919529039](https://github.com/DrApkFile/Imara/actions/runs/48919529039)
passed the window and all safeguard tests, restored/validated the three keys and
confirmed **143.125 GNOT each**, then refused fresh CoinGecko/CMC spread of
3.2605%, above the unchanged 3% guard. Kraken's latest trade
was stale. No submission or submission fee occurred. The complete refusal is in
`fourth-run-failure.log`; `latest-result.json` records the public quotes and
balances. The first newly priced Live screenshot remains pending a successful
market round; the workflow captures/retains it automatically after a successful
post. No artificial or stored price is used to force that result.

The workflow is configured for 45-minute UTC slots, explicitly enabled, and has
hard pause boundaries. During this check only dispatched attempts were observed;
no new scheduled run was observed. GitHub scheduling delays/dropouts and source
refusals can leave the oracle frozen; continuous 900-block availability is not
claimed. Onyx operations pause at December 16 13:00 UTC and the reduced fallback
is December 17 12:00 through December 19 00:00 UTC.
