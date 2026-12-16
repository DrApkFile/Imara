# Imara web

Standalone Vite + React + TypeScript client for **Onyx testnet (`onyx-1`)**.
Testnet only. Unaudited. No backend, credentials, API keys or server functions.
Live uses immutable **imara/v2** with Clarion; Demo uses **imara/demo3** with a
clearly labelled deployer-set DemoFeed. Balances and oracle availability are real
chain reads. The Imara team controls the three testnet Clarion attesters.

Hosted app: [useimara.xyz](https://useimara.xyz/) (the earlier [imara-omega.vercel.app](https://imara-omega.vercel.app/) address serves the same build).

The dismissible Start here strip links to the faucet, trove, Stability Pool and
Savings sections. Dismissal is remembered locally when browser storage is
available. The wallet dropdown reads GNOT and the selected instance's IMD from
Onyx, copies the public address, and disconnects the app session. Disconnecting
does not revoke the site's permission in the Adena extension.

## Returning wallets and independent reads

The URL (`?instance=demo` or `?instance=live`) wins over the saved instance.
Page paths and unfinished Borrow, Earn and Redeem inputs survive reloads;
drafts are separate for each instance and page, and clear only after an included
successful transaction. Storage failures are caught so the current visit works.
Only the connection flag and public address are remembered. Returning sessions
wait up to three seconds for Adena and call `GetAccount` silently. The same
address on `onyx-1` is required; a locked, missing, changed or revoked wallet
clears the remembered connection without a popup or error. Disconnect clears it.

New wallets normally have no trove and zero IMD, SP and sIMD balances. Each field
updates independently; a failed field keeps its last successful value with a
refreshing note, or stays `—` if no value has been read. Connection details retain
the exact failed read. Oracle health is independent of aggregate dashboard totals. Reads
are limited to four in flight, with price, parameters and GNOT balance queued
first. A read retains its slot across retries, and the automatic refresh timer
waits for the current snapshot to settle. Browser reads use uncached same-origin
`/rpc/status` and `/rpc/abci_query` rewrites to the canonical Onyx RPC,
with verified read-only failover through `/rpc-backup/` to ITRocket's Onyx node;
Adena signing keeps the canonical network URL. The rewrites expose no broadcast
endpoint and hold no credentials. Optional SP, savings and IMD reads do not disable Open. A missing price,
parameter or native balance is identified explicitly. After transaction inclusion,
the client waits for a later block before refreshing all reads automatically.

At a fresh Demo price of $1, borrowing 3 IMD adds a 0.015 IMD fee and 0.5 IMD
reserve. The 150% minimum therefore needs **5.2725 GNOT**, plus transaction
costs: 5 GNOT / 3 IMD is below MCR; 6 GNOT / 3 IMD is valid. A stale DemoFeed
still correctly blocks price-dependent actions. It is separate from missing
position data.

## Run locally

From `web/` with Node 22.12+ (verified with Node 24):

```sh
npm ci
npm run dev
```

Open the printed local URL. Connect the [Adena extension](https://adena.app/)
with its network set to **Onyx, chain ID `onyx-1`**. Returning visits handle
Adena's `ALREADY_CONNECTED` response and still verify the current account. The network RPC is
`https://rpc.onyx.testnets.gno.land:443`. The app checks the selected chain and
account again before signing. Without Adena, public system information remains
available and inputs can preview an opening trove.

## Vercel dashboard settings

Import **DrApkFile/Imara** in the Vercel dashboard and use exactly:

| Setting | Value |
|---|---|
| Root Directory | `web` |
| Framework Preset | `Vite` |
| Build Command | `npm run build` |
| Output Directory | `dist` |
| Install Command | `npm ci` |
| Node.js Version | `24.x` |
| Environment Variables | None |

These settings follow the [Vercel build configuration](https://vercel.com/docs/builds/configure-a-build)
and [supported Node.js versions](https://vercel.com/docs/functions/runtimes/node-js/node-js-versions).

The hosted app uses the `web` project root. `vercel.json` rewrites SPA
routes to `/index.html`. All config is committed under `web/`; deployment needs
no root build configuration and no secrets.

## Data and transaction behavior

`src/config.ts` holds the RPC URL, chain ID, explorer, faucet and realm paths.
Reads use browser `fetch` against RPC `abci_query` (`vm/qeval` and `vm/qrender`),
plus `status` and `tx` for chain identity and transaction inclusion. No indexer
or backend is needed. CORS was verified in a real Chromium browser.

- Borrow opens and adjusts a trove one operation at a time; Close compares effective
  debt minus reserve to the connected account's actual IMD balance. Claim surplus
  is available when a redemption has left collateral for the owner.
- Earn reads compounded SP principal and pending GNOT from the contract (no client
  reimplementation of product/sum snapshots). Savings deposits take IMD and
  withdrawals take sIMD shares. The realised rate is read from the realm, including
  its 22,600-block history gate and block-time assumption.
- Redeem previews the first 20 effective troves in on-chain index order. It mirrors
  skip-below-MCR, system TCR, dust stopping, full closes and rounding, and sends the
  displayed fee limit. A call can redeem less than requested.
- System reads totals, supply, custody, unallocated fees, actual oracle availability,
  sample ages and freshness window. Its ledger pages through 20 troves at a time.

Adena uses `window.adena.AddEstablish`, `GetAccount` and `DoContract` with
`/vm.m_call` (MsgCall), with Onyx `networkInfo`. Native `send` is allowed only for
OpenTrove and AddColl, denominated in `ugnot`. MsgCall also carries an explicit
`max_deposit` storage ceiling. It is capped at 10 GNOT and bounded by the current
wallet native balance after collateral and a configured 0.1 GNOT gas buffer.
These are transport limits, not estimates of actual fees. A tiny explicit ceiling
is retained for zero-storage exits when the balance is low. Adena estimates and
shows actual gas/storage costs. The current encoder was checked at commit `56b288b0b245e881437deb4bd6c013867cf9ba98`
([source](https://github.com/onbloc/adena-wallet/blob/56b288b0b245e881437deb4bd6c013867cf9ba98/packages/adena-module/src/utils/messages.ts)). Every returned hash is displayed,
including hashes for rejected transactions when Adena returns one. Inclusion is
checked on the RPC before declaring confirmation. RPC confirmation failure leaves
the hash visible and tells the user to reconcile before retrying. State refreshes
after each transaction, on demand and every minute while idle. Account/network
changes are verified immediately before every write; reconnect to display a changed
wallet account. The app never signs automatically or stores keys.

Fresh oracle data is required for opening, borrowing, withdrawing collateral,
liquidation and redemption. When a verified oracle read is unavailable, the app says **Frozen: price
unavailable**, explains why and disables these operations. Repay, AddColl, Close,
SP and Savings work from independent account/parameter reads. A complete RPC outage
also prevents reading the state needed to validate a transaction. Last successful
figures remain visible with a refreshing note and their observation block/time;
those saved figures do not enable transactions. Fields without any saved read
remain `—`.

Previews use BigInt and preserve each contract rounding step. GNOT/IMD have six
decimals; USD prices have eight. Fees round up. ICR first floors collateral value,
then floors the ratio; savings conversions round down. Monetary displays preserve all six token/native decimals and eight price decimals,
trimming only trailing zeros. No decimal floating-point amount is passed to a contract.
The displayed liquidation threshold is the smallest price that still meets MCR;
a lower price is liquidatable. The faucet link shows the minimum collateral for
the smallest allowed borrow, including rounded fee and reserve, plus a reminder
to leave GNOT for gas/storage. Actual transaction costs are shown by Adena.

Independent RPC reads can span blocks. The footer identifies an observed block,
not an atomic snapshot guarantee. Previews are estimates of current state; execution
rechecks contract conditions. Saved prices are historical, never fresh oracle
results or permission to transact. No prices or returns are invented.
Clarion requires a fresh quorum at query time; attestation availability depends
on the operating schedule described in the repository README.

API formats checked against [Adena transaction docs](https://docs.adena.app/integrations/transactions/sign-and-send-a-transaction)
and [account docs](https://docs.adena.app/integrations/get-account-info), including
the documented [connection error types](https://docs.adena.app/integrations/errors).

## Validation and screenshots

```sh
npm run build
npm run lint
npm test
```

Shared integer fixtures are in `tests/contract-vectors.json`, generated by
`../scripts/web-vectors.py` (seed 62419) and checked by both the actual Gno helpers
in `gno/r/imara/v2/web_vectors_test.gno` and `tests/math.test.ts`. Separate Gno
redemption cases exercise actual trove opens and redemption plans against the same
TypeScript expectations. Tests cover protocol rounding, dust, traversal limits,
overflow, malformed RPC responses, wallet account/network changes, native-send
restrictions, rejected approvals and transaction inclusion failures.

Browser QA: start `npm run dev`, then from `web/` run
`node tests/browser-check.mjs`. It selects the real public deployer address through
an explicitly **read-only wallet shim**. All displayed balances, prices and positions
come from the real RPC. The shim's DoContract always throws: no test signs or broadcasts.
The installed Chromium path can be set with `PLAYWRIGHT_CHROMIUM_EXECUTABLE`.
Screenshots and logs are in [`evidence/web`](../evidence/web). Live and Demo desktop
screenshots cover all four pages, plus mobile layouts and an induced RPC error.
Browser QA covers UI states, provider responses and chain reads. Signed Onyx
protocol transactions are recorded in the deployment evidence.

R7 regression and screenshot matrix: with the app running, use
`PLAYWRIGHT_CHROMIUM_EXECUTABLE=/usr/bin/chromium node tests/r7-check.mjs`
(omit the executable override when using Playwright's bundled Chromium).
It covers onboarding and blocked localStorage, untouched inputs, wallet controls,
all four pages on desktop/mobile, actual oracle freezes and an induced RPC outage.
`IMARA_WEB_URL` can select a different app origin. `polish.test.tsx` uses isolated
render fixtures to check the 50 GNOT shortcut boundary and rate display; those
fixtures never supply screenshot data or chain evidence.

For the manual extension check, open `/borrow?instance=demo` on the hosted app,
connect Adena on Onyx with an existing Demo trove and at least 2 IMD plus GNOT
for collateral and transaction costs. Add 1 GNOT collateral, deposit 1 IMD to SP,
deposit 1 IMD to Savings, then withdraw the sIMD shares minted by that deposit.
Wait for confirmation and refreshed balances between calls. Review every action,
amount, gas and storage cost in Adena before approving. These operations remain
available while DemoFeed is stale. Save each returned hash and confirmation
screenshot for the browser approval record.

## Wallet detection and RPC recovery

Connection is click-only: there is no mount-time auto-connect. A missing Adena
provider is polled every 100 ms for up to three seconds after Connect; the window
load event also triggers a check. Adena's current injection source assigns
`window.adena` without emitting a dedicated ready event. Detection failure gives browser-neutral extension-startup guidance instead of
assuming the extension is uninstalled or referring to Chrome-only settings.

Reads use a 15-second timeout per attempt, with at most three attempts and
300/600 ms backoff. Cancellation stops obsolete requests and retries. Identical
requests share a promise within each snapshot, removing duplicate params/status
reads (and Demo's duplicate oracle read). Independent reading results appear as
they finish, so optional freshness details do not hold back the status display.

A successful oracle read reporting `available=false` is Frozen. An incomplete or
failed read shows a neutral refreshing note with Retry and expandable details,
never a claimed protocol pause. Each successful reading is saved independently,
including partial snapshots; blocked storage falls back to this visit's memory.
Saved values survive reloads, are scoped by chain, immutable realm, instance
and connected address, and show the last price's block/time. Public protocol
values can be shared across addresses; cached wallet balances cannot.
Malformed, mismatched, future-dated and more-than-seven-day-old saved entries
are ignored. Cached data may appear in estimates while refreshing; each action
requires its own fresh reads. An optional totals/savings failure does not block
OpenTrove when price, parameters and native balance are fresh.

Onyx reads fail over to [ITRocket's public Gno testnet RPC](https://itrocket.net/services/testnet/gnoland/)
through fixed same-origin `/rpc-backup/{status,abci_query,tx}` routes. Live
probes confirmed synced `onyx-1` and actual Demo realm reads. A secondary-node
identity check requires that exact chain, an explicit synced flag and a recent
block before accepting data; it is shared across concurrent reads and renewed
after 30 seconds. Successful failover prefers that node for following reads.
The UI identifies ITRocket after failover. A read gets at most three total
attempts across the two endpoints, with 15-second timeouts and 300/600 ms backoff;
the shared secondary identity check has its own 15-second timeout.
Neither proxy exposes a broadcast route;
Adena retains its canonical signing URL. Mainnet never uses the Onyx fallback.

The official [latest testnet RPC](https://docs.gno.land/resources/gnoland-networks/)
is an alias, not an independent provider. Provider availability is measured,
not guaranteed. Probe results and failed attempts remain in
`evidence/web-resilience/`.

`node tests/resilience-browser.mjs` exercises outage/failover/reload recovery,
instance isolation, true frozen mode and stale-action guards with isolated
fixtures. Set `IMARA_BROWSER=firefox` or `webkit` for another engine. Its wallet
fixture refuses signing; its screenshots are explicitly fixture evidence.

`node tests/connection-browser.mjs` tests missing/delayed wallet injection, all
three price/connection states, retry recovery and cached block labels. Set
`IMARA_WEB_URL=https://imara-omega.vercel.app` to run against deployed assets.
Its RPC responses are explicit isolated test fixtures, not live chain evidence;
no transaction can be signed or broadcast by the injected QA wallet.


## Browser compatibility

The client uses the same Adena API in Firefox and Chromium; no Chrome extension
APIs are used by the website. A partially injected provider is polled until its
connection methods are ready. To run regression checks in a specific engine:

```sh
IMARA_BROWSER=firefox node tests/connection-browser.mjs
IMARA_BROWSER=chromium node tests/connection-browser.mjs
IMARA_BROWSER=webkit node tests/connection-browser.mjs
```

Install the corresponding Playwright browsers/dependencies first. These checks
use a simulated, read-only provider to verify client behavior in each engine.
Wallet operations require an Adena extension that injects its provider into that
browser. Public protocol views work without an extension.

A separate check of the installed Adena 1.24.0 Firefox package in a fresh native
Firefox 157.0.1 profile reproduced a provider-injection failure on the hosted
app. Its content-script dependency throws `EvalError: call to Function() blocked
by CSP` in `assets/lib.esm-CMbs6j4G.js`. That error occurs within the add-on;
website code cannot repair the extension's content-script bundle. No security
preferences or installed add-on files were changed. See `evidence/web` for the
native-extension evidence and the separate simulated-provider browser matrix.

To check the actual extension separately, install Selenium in a temporary Python
environment and run `ADENA_XPI=/path/to/adena.xpi python tests/firefox-addon.py`
from `web/`. It uses an empty Firefox profile, installs only extension code and
records startup errors; it never copies an existing profile or requests signing.
The report records provider availability and the extension startup response.


## Official integration audit — 2026-12-11

The integration was checked against the current official references:

| Area | Verified implementation | Reference |
|---|---|---|
| Provider | Detect `window.adena`, then wait for the connection methods | [Adena detection](https://docs.adena.app/integrations/detect-wallet) |
| Connection | `AddEstablish("Imara", ["onyx-1"])`; handle `ALREADY_CONNECTED`; read `GetAccount` | [Connection](https://docs.adena.app/integrations/establish-connection), [account model](https://docs.adena.app/integrations/get-account-info) |
| Signing | `DoContract` with `/vm.m_call`, caller/send/pkg_path/func/args and Onyx networkInfo | [Adena transactions](https://docs.adena.app/integrations/transactions/sign-and-send-a-transaction) |
| Network | Onyx `onyx-1`, RPC `https://rpc.onyx.testnets.gno.land:443` | [Gno networks](https://docs.gno.land/resources/gnoland-networks/) |
| Reads | URI query transport, hex-encoded byte input, ResponseBase error/data decoding | [Gno RPC](https://docs.gno.land/resources/rpc-endpoints/) |
| Storage | Explicit native storage ceiling, with actual fees reviewed in Adena | [Gno storage deposits](https://docs.gno.land/resources/storage-deposit/) |

[GnoConnect metadata](https://docs.gno.land/resources/gnoconnect/) is the separate
URL/TxLink integration standard. The app uses Adena's documented JavaScript API;
its on-chain Render pages supply the Gnoweb transaction links.

The deployed v2 contract imports Clarion v3. Direct on-chain audit reads returned
zero fresh GNOT/USD attesters and `ok=false`; the active freshness window is 900
blocks and quorum is three. Clarion v4 also returned no quorum and listed no
feeds. The UI displays the measured fresh/required count alongside Frozen.

At the audit, the scheduled attester run completed its date-window check and
skipped `attest` under the then-current December 17 start. The user subsequently
approved the December 11 early start: every 45 minutes until December 16 at
13:00 UTC, then pause; Onyx fallback December 17 at 12:00 through December 19
at 00:00 UTC. See [the current funding plan](../evidence/R0-funding-final.md).
The audit's read-only preview successfully
validated two real market sources; no price was submitted during this audit.
Raw RPC responses and workflow job results are in `evidence/web/official-audit-*`.


## Real Adena run and transaction receipts — December12

Native Chromium/Adena signing on the hosted Demo3 was verified for the user's
nondev address: OpenTrove, AddColl1 GNOT, DepositSP1 IMD, DepositSavings1 IMD
and WithdrawSavings709528 shares all succeeded. Exact caller, arguments, send,
height, result and hash are in [DEPLOYMENTS.md](../evidence/DEPLOYMENTS.md).
The current liquid balance is1.999999 IMD;1 IMD is separately deposited in SP.

Borrow uses one official Onyx gnoweb `:trove/address` Render for collateral,
debt, IMD balance, amount needed to close and surplus. `/api/position` is a
no-store read-only Vercel function pinned to the configured Onyx realms and
validated public address. It requests raw markdown and checks the returned
owner. Every field is parsed independently; failed fields stay unavailable.
This avoids the observed public-RPC `BalanceOf(address(...))` qeval timeout.
The read source and exact failed reads are visible beneath the position.

Each action shows a receipt with amount, status, hash when available, copy and
GnoScan link. Failed responses preserve returned hashes. Recent activity stores
up to30 public records per connected address locally; it describes transactions
from this browser. Old transactions from before this feature are preserved in
the deployment evidence rather than inserted into local history. No keys are
stored. Onyx native tx indexing is disabled: `/indexer` forwards read-only queries
to the official Onyx indexer for exact-hash confirmation and later-block polling.
The browser never resubmits a transaction during confirmation.

```sh
npm run lint
npm run build
npm test
# UI scenarios with isolated chain/wallet fixtures (choose each browser engine):
IMARA_BROWSER=chromium node tests/fresh-account-browser.mjs
IMARA_BROWSER=firefox node tests/fresh-account-browser.mjs
IMARA_BROWSER=webkit node tests/fresh-account-browser.mjs
# Production address check: real chain reads; public address only, no signing:
node tests/verify-user-balance.mjs
```

## GnoSwap market quote

The Live instance shows its actual IMD/wugnot 0.3% pool spot price beside the
$1 target peg, plus a token-specific Trade on GnoSwap link. Select the matching
network through its verified host: `onyx.gnoswap.io` for Onyx, `gnoswap.io` for mainnet. Demo IMD is a different token and has no market quote here.
The native rate comes from the pool's Q96 price and is accepted only with
nonzero pool liquidity. wugnot's base unit is ugnot: its registry decimals are
zero, while the displayed GNOT conversion still uses 1e6 ugnot/GNOT.

USD conversion requires a fresh selected protocol GNOT/USD oracle read; otherwise
the native GNOT/IMD rate stays visible with USD explicitly unavailable. Last
successful pool quotes survive outages and reloads with a historical block/time
and refreshing label. Pool reads use the same bounded retry/failover transport,
start after the essential protocol reads, and do not gate protocol actions.
This is a thin initial liquidity position, not an oracle or an executable quote
including slippage. No protocol action uses the GnoSwap price.

[Onyx pool, position #31 and measured costs](../evidence/gnoswap/README.md).
`node tests/gnoswap-browser.mjs` checks the deployed UI against actual chain reads,
then induces only pool transport failures to verify cache/reload recovery and
Live/Demo separation. No wallet is connected and no transaction is signed.
