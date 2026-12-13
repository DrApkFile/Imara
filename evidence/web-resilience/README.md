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
