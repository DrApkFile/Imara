# Fresh-account and reload verification — December 11

Address: `g18m7y7a9kdq08k07pcv9jfa7p8s24jk4ha54yrf`, funded with 100 Onyx
GNOT by the user-requested transfer. It is a separate account from imara-dev.

## Reproduction and root cause

`before-raw-reads.json` records successful Demo3 params, native balance
100000000ugnot, BalanceOf=0 and SurplusOf=0, together with timed-out GetTrove,
SavingsSharesOf, SPDepositOf and SPGainOf requests. The separate
`get-trove-raw.json` retry returned a valid `{Collateral: 0, Debt: 0}` struct.
Address encoding and zero values are valid. The previous `account()` combined
seven reads with Promise.all, so one failed optional read discarded every
successful field. Its generic form guard then displayed “Position or parameters
unavailable” and disabled Open. Aggregate dashboard reads also gated oracle
health and a global loading flag gated every form.

Each field now publishes independently, keeps unknown values as `—`, and reports
its exact failed read. Open depends on its actual required fields rather than
optional savings/SP/token totals or overall loading. Oracle health is read
independently, and no more than four RPC requests run concurrently. No artificial
zero or price is substituted after a failed read.

Instance URL takes precedence over stored preference. Drafts persist by
instance/page; successful included transactions clear the relevant draft, while
failed transactions preserve it. Silent wallet restoration waits for Adena and
checks the remembered address on Onyx using GetAccount only. Changed, absent,
locked and wrong-chain wallets clear silently; disconnect clears the flag.
Following transaction inclusion, the app waits for a strictly later chain height
before automatically refreshing reads, without another submission.

## Validation

Lint and build pass; 165 web, 243 Gno and 38 attester tests pass.
Chromium, Firefox and WebKit each pass 11 browser scenarios (33 total).
`implementation-verification.json` indexes the raw logs. Browser interaction
cases use explicit wallet/RPC fixtures; their two synthetic signing calls do not
broadcast anything. The real public-address Vercel check is recorded separately.
Early typecheck errors were corrected before the final passing build; intermediate
logs remain alongside the final logs.

At a fresh Demo price of $1, 5 GNOT / 3 IMD is below MCR once the 0.015 fee
and 0.5 reserve are included. It needs 5.2725 GNOT before transaction costs;
6 GNOT / 3 IMD passes. The real DemoFeed was stale during the initial raw read,
so price-dependent actions correctly remain gated by its freshness separately
from account reads.

## Deployed follow-up and transport correction

The first real-RPC Vercel attempt is retained in `vercel-fresh-account.json`,
`vercel-live-check.log` and `vercel-fresh-check-failed.png`. It received no RPC
responses and timed out waiting for the native balance. The 60-second automatic
refresh aborted snapshots while queued read retries were still pending. Direct
server status checks also timed out (`rpc-connection-direct.json`).

The follow-up keeps a slot for all attempts of a read, waits for snapshot
completion before automatic refresh, and uses fixed no-store Vercel read proxies
for status, abci_query and tx to the same canonical Onyx host. Wallet signing is
unchanged. Chromium and Firefox each pass the new 12-scenario suite including a
read delayed beyond 60 seconds; WebKit verification is recorded separately.
The initial proxy fixture attempts timed out on page loading; the isolated suite
now aborts external font requests and waits for DOMContentLoaded. Retained failed
fixture logs are named `browser-proxy-*` and `browser-proxy2-webkit.*`.

Final proxy follow-up: 166 web tests, lint, build and 243 Gno tests pass.
Chromium and Firefox pass 12 scenarios each in `browser-proxy2-*`;
WebKit passes 12 with zero browser errors in `browser-proxy4-webkit.*`.
A prior WebKit run completed all assertions but reported fetch errors during
clock-test teardown; the harness now waits for reads to finish before closing
and starts the clock regression after closing the previous page. That earlier
run is retained in `browser-proxy3-webkit.*`. `proxy-verification.json` indexes
the successful follow-up runs. GET and POST status probes both returned real
HTTP 200 responses when connectivity recovered (`rpc-transports-dec12.json`).

## Verified production result

Vercel serves the proxy build from `4372e3b` (`vercel-deployment-proxy.json`).
The final real-RPC check uses the separately funded public address and confirms
**100 GNOT, no trove, zero IMD and zero sIMD**. Reload preserves Demo in the
URL, the 6-GNOT / 3-IMD draft and the remembered address: one AddEstablish call
on the explicit connect, two GetAccount calls including silent restoration, and
zero JavaScript errors. All balances and prices are unmodified real RPC data;
public-address selection has no signing capability. No transaction was sent.

Final screenshots (all required reads settled before capture):

- `proxy-vercel-final/vercel-fresh-borrow-desktop.png`
- `proxy-vercel-final/vercel-fresh-borrow-mobile.png`
- `proxy-vercel-final/vercel-fresh-earn-desktop.png`

`proxy-vercel-final/vercel-fresh-account.json` includes requests, responses and
page text. `proxy-vercel-final/rpc-readback.json` confirms real native data and
HTTP `Cache-Control: no-store` from the production proxy. The earlier successful
capture in `proxy-vercel/` retained some in-flight indicators; the final capture
waits for the complete snapshot. `production-verification.json` summarizes the
final evidence, including another passing 243-test Gno run before committing it.

The DemoFeed is expired at verification. The UI correctly identifies this as
Frozen and still displays the fresh account balances. Open requires a fresh
DemoFeed independently of the position/parameter fixes. Live attestation has
separately refused market spread above 3%; no price or successful transaction
is fabricated to bypass either condition.
