# Web read resilience — 13 December 2026

Scope: browser reads only. No contracts, signing payloads, or deployed realms changed; no transactions were sent by these checks. Existing feed automation was left alone. Other agents’ README, judging, rehearsal and mainnet work is preserved.

## Behavior

- Up to three read attempts, 15-second timeouts and 300/600 ms backoff; four concurrent reads and shared duplicate requests remain bounded.
- Canonical Onyx RPC first; independent ITRocket Onyx RPC through read-only same-origin rewrites as fallback. Successful endpoints are preferred on later requests. Before accepting backup data, verify `onyx-1`, synced status, positive height and a block timestamp within two minutes. Reject wrong-chain or stale nodes. Mainnet and Adena signing keep their existing endpoints.
- Each successful field is remembered separately in bounded, validated local browser storage, scoped to chain, immutable realm, instance and account. Public readings may be reused across accounts; wallet balances cannot. Cached amounts survive connection failures and reloads with a neutral refreshing note and the last price observation block/time. Empty fields remain dashes.
- Fresh reads alone enable transactions. Optional missing fields do not block unrelated actions. A confirmed unavailable oracle still shows Frozen; a timeout cannot establish a new oracle freeze.

## Endpoint checks

The [official network documentation](https://docs.gno.land/resources/gnoland-networks/) describes `rpc.latest.testnets.gno.land` as an alias of canonical Onyx, so it is not an independent fallback. The independent endpoint is published by [ITRocket](https://itrocket.net/services/testnet/gnoland/): `https://gnoland-testnet-rpc.itrocket.net`.

`endpoint-canonical.json`, `endpoint-itrocket.json` and `endpoint-latest-alias.json` retain live status responses. The ITRocket node independently returned `onyx-1`, synced, height 1818611 at 00:47 UTC. `read-itrocket-get.json` retains an actual successful Demo OraclePrice GET at 00:51 UTC: 100000000, available=true, DemoFeed set at height 1818481. Earlier uncustomized GET probes returned HTTP 403 and a POST probe returned a parameter-encoding error; those failed probes remain in this directory. The app uses GET through same-origin rewrites.

## Validation

- `tests-final.log`: 217 web tests passed across 11 files.
- `lint-final.log`: ESLint passed with zero warnings.
- `build-final.log`: TypeScript and Vite production build passed.
- `gno-before-commit.log`: full actual Gno suite, 379 passing tests; no contract changes.
- `browser-final-chromium/results.json` `browser-final-firefox/results.json` and `browser-webkit-final/results.json`: nine isolated fixture scenarios each (27 total), no browser errors or signing attempts. These cover failover, outage, reload, scope isolation, recovery, stale action guards and verified vs cached oracle freeze.

Browser fixtures are explicitly not chain evidence. Earlier fixture selector, timing and wallet-shape failures remain in their original folders/logs; final results are recorded separately. `connection-browser-recheck.json` records another nine passing Chromium connection checks, including delayed Adena injection. WebKit’s first run hit a five-second fixture wait on this busy workstation; a 15-second wait passes all nine scenarios. Real Vercel verification is recorded after deployment under `vercel/`.

## Deployed Vercel verification

Code commit: `c183d7296b4b07114b4890950f2e298ec7dca196`. GitHub's Vercel check succeeded. `deployment-verified.json` records that the public JavaScript and CSS match the local production build byte-for-byte (SHA-256).

At 01:28 UTC, a fresh Chromium session on `https://imara-omega.vercel.app/system?instance=demo` showed **DemoFeed · price available** on desktop and mobile. It read a $1 DemoFeed, set at block 1818934, with observation block 1819291 and sample age 357/900 blocks. The canonical RPC returned a real HTTP 502 during this check; the app recovered via ITRocket and displayed the actual values. `vercel/verification.json` records no browser errors and no transactions.

A separate public-URL check blocked only canonical RPC requests and left the secondary requests connected to the real chain. It confirmed the available DemoFeed and actual system totals through the deployed secondary rewrite. Blocking both transports then kept those actual values visible with the neutral refreshing note, including after reload. Only transport failures were induced: no price, balance or RPC response was fabricated. `vercel/live-resilience.json` records all three passing checks.

Screenshots:

- `vercel/demo-price-desktop.png`
- `vercel/demo-price-mobile.png`
- `vercel/real-secondary-price-desktop.png`
- `vercel/real-cached-outage-desktop.png`
- `vercel/real-cached-outage-mobile.png`

The first deployment-evidence Gno rerun was terminated by SIGTERM after 229 passing tests, with no reported test failure (`gno-before-evidence-commit.log`). A separate complete rerun passed all 379 tests with exit code 0; its log and exit result are retained in `gno-before-evidence-recheck.log` and `gno-evidence-exit.json`. The temporary local preview was stopped after browser QA; no development server was left running.
