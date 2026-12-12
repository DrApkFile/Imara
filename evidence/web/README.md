# Web verification evidence

## Official documentation and live-feed audit — 2026-12-11

Adena detection, connection, account, error and transaction documentation were
cross-checked against `wallet.ts`; Gno's network, RPC, GnoConnect and storage
references were checked against the web transport. The documented API sequence
and message fields match. The connection request now explicitly asks for Onyx.
The web README contains the reference links and coverage table.

Raw read-only evidence:

- `official-audit-oracle-browser.json`: Onyx reported `onyx-1`, synced, block
  1790895. Imara's immutable realm returned unavailable; the current v3 submission
  list was empty. Some independent RPC requests timed out and are retained.
- `official-audit-oracle-versions.json`: direct v3 `GetPrice("GNOT/USD")` returned
  `(0 int64), (0 int), (false bool)`. V4 returned the same and `ListFeeds()` was nil.
- `official-audit-oracle-cli.json`: active v3 parameters are 900 fresh blocks and
  quorum three; `GNOT/USD` exists. CLI transport failures are also recorded.
- `official-audit-attester-jobs.jsonl`: the latest scheduled workflow's window job
  succeeded while `attest` was skipped by the December 17 gate. A green workflow
  result here is a successful window check, not a price submission.
- `official-audit-attester-dry-run.jsonl`: two fresh real sources passed the
  configured agreement check; the preview ended with `submitted=false`.

Audit validation: 146 web tests, 243 Gno tests and 23 attester safeguard tests
passed, together with lint and the production build. The Chromium, Firefox and
WebKit regression files `official-audit-{chromium,firefox,webkit}.json` each
record nine successful client-state scenarios with zero broadcasts.

The measured cause of this freeze is absence of fresh GNOT/USD quorum in the
configured realm. A v4 UI-only switch would not change v2's immutable import and
v4 has no quorum either. The audit sent zero transactions and changed no oracle
prices, keys, attester schedules or protocol contracts. The UI now states the
measured fresh/required attestation count.


## Firefox investigation — 2026-12-11

`firefox-native-addon.json` and `.log` record native Firefox 157.0.1 with a code-only
copy of the active Adena 1.24.0 package installed temporarily in a fresh profile.
No wallet/profile data was copied and no signing or broadcasts occurred. The
page provider remained undefined after 20 seconds. `firefox-addon-csp-error.log`
contains the extension's startup failure: `call to Function() blocked by CSP`
in `assets/lib.esm-CMbs6j4G.js`. Its Lodash global-detection fallback attempts a
Function constructor in Firefox's extension content-script context.

An isolated diagnostic package replacing that one fallback with globalThis was
also tried, without modifying the installed add-on or changing CSP. It got past
that error but exposed another dependency failure, `n.for is not a function` in
`assets/auto-lock-timer-DzTzO2bK.js`; the provider still remained undefined. These
are retained failed diagnostic experiments, not a working extension fix.

Client validation: 142 web tests, 243 Gno tests, clean lint and a production
build. `browser-compat-{chromium,firefox,webkit}.json` and matching logs record
nine scenarios in each engine (27 total), with no page errors or broadcasts.
`browser-hosted-{chromium,firefox,webkit}.json` and matching logs repeat all
27 checks against https://imara-omega.vercel.app after matching its production
asset `index-D1bsoTCb.js` to the local build.

These client-state checks use explicit read-only provider/RPC fixtures.
Native-addon startup and signed Onyx protocol operations have their own evidence records. WebKit's Ubuntu runtime dependencies were extracted into a
temporary directory on this Arch host, without changing system libraries.

Imara now uses browser-neutral detection guidance and waits for connection
methods on partially initialized providers. Node status checks report the exact
chain mismatch or syncing block; boolean/string false sync flags are handled
explicitly, and unknown status values still fail closed. Cross-engine client
checks and native extension startup have separate evidence records.


## Connection fixes — 2026-12-11

Implementation commit: `478c9f7`. Production Vercel assets matched the local
build (`index-DI_6vMbw.js`). Lint/build passed; 136 web tests and 243 Gno tests
passed. The Gno suite was rerun before recording this evidence.

`connection-browser-hosted.json` and `.log` record all six browser scenarios
against https://imara-omega.vercel.app: click-only wallet detection, three-second
missing-provider guidance, delayed injection, RPC failure/retries with a cached
block label, true oracle freeze, and recovery to an available price. These
scenarios use explicitly isolated RPC fixtures and a read-only wallet shim.
They made zero broadcasts and produced zero page errors.

`connection-live-hosted.json`, `.log` and `.png` are a separate, unmodified Live
check of the deployed URL. All nine actual RPC reads completed in approximately
5.86–5.96 seconds. The actual Clarion-backed oracle reported unavailable and the
app correctly displayed Frozen; no wallet error appeared on load. No manually
submitted oracle prices, signing keys or transaction broadcasts were involved.

Diagnosis: the old UI equated every absent system response with a protocol
freeze. It also gated display of completed reads on the slowest optional read,
and fetched params/status twice (Demo also fetched OraclePrice twice). The fix
separates read failure from a negative oracle response, publishes reads as they
finish, shares duplicate requests, retries transport failures with 300/600 ms
backoff and a 15-second timeout per attempt, and retains the last successful
snapshot in memory for reference only. Cached prices never drive transactions.
These measurements do not establish the cause of the original user's network
timeout or identify Clarion qeval as uniquely slow; the earlier CLI probe timed
out even on status, whereas the subsequent hosted browser reads succeeded.

Adena's injection source assigns window.adena without a dedicated ready event
(https://github.com/onbloc/adena-wallet/blob/main/packages/adena-extension/src/inject.ts).
Detection polls every 100 ms after Connect and also checks at window load.
There was no auto-connect on mount in this client; connection remains click-only.
Failed local harness attempts are retained alongside successful runs.


## R7 — 2026-12-09

The R7 captures supersede the root-level screenshots from R6. Historical images
under `first-verified-captures/` remain unchanged. Both Live and Demo were actually
frozen at capture time; no oracle prices were written or substituted.

Validation: 127 web tests in four files (`r7-tests-polish.log`), 243 Gno tests
(`r7-gno-tests.log`), lint and production build. `r7-browser-check.json` records
the current screenshot manifest, six browser regression groups and zero page
errors/broadcasts. `r7-frozen-check.log` and `natural-frozen-check.json` independently
verify that actual Clarion expiry blocks risk increases while funded AddColl,
Repay, SP and Savings remain enabled. Render fixtures are confined to unit tests.
Failed and interrupted attempts remain in the R7 logs and first/second manifests.

Current screenshot set (37 files; every page is Borrow, Earn, Redeem or System):

- `live-{borrow,earn,redeem,system}.png`
- `demo-{borrow,earn,redeem,system}.png`
- `mobile-live-{borrow,earn,redeem,system}.png`
- `mobile-demo-{borrow,earn,redeem,system}.png`
- `frozen-live-{borrow,earn,redeem,system}.png`
- `frozen-demo-{borrow,earn,redeem,system}.png`
- `mobile-frozen-live-{borrow,earn,redeem,system}.png`
- `mobile-frozen-demo-{borrow,earn,redeem,system}.png`
- `initial-live-borrow.png`, `wallet-dropdown.png`, `mobile-wallet-dropdown.png`
- `rpc-error-state.png`, `mobile-rpc-error-state.png` (intentionally blocked RPC)

The browser approval checklist for [the hosted app](https://imara-omega.vercel.app/)
is in `web/README.md`. Its four transaction hashes and confirmation screenshots
are recorded in `evidence/DEPLOYMENTS.md` when supplied.

## R6 evidence retained below

The eight desktop captures `live-{borrow,earn,redeem,system}.png` and
`demo-{borrow,earn,redeem,system}.png` show the actual deployed v2/demo3 realms.
`browser-check.json` records their timestamps, visible text and zero page errors.
`mobile-demo-borrow.png` and `mobile-live-system.png` verify a 390 px viewport with
no horizontal overflow. `rpc-error-state.png` intentionally blocks the RPC to
verify error handling and disabled actions. Initial screenshots/logs and failed
browser-command attempts are retained alongside the successful run.

The connected-account captures use a read-only Adena shim selecting the real public
imara-dev address. **Every balance, price, debt, fee and share value is read from
Onyx or calculated from those reads.** The shim's DoContract always throws; the browser QA record contains zero broadcasts. No wallet keys or mnemonics were loaded in
Chromium. Real signed protocol operations are recorded separately in T01-live-v2
and M6-demo3 evidence. The Adena approval checklist is in `web/README.md`.

`initial-live-borrow.png` shows the honest disconnected state (unknown account
values displayed as `—`). The main captures include previews from user-entered
amounts and actual connected public-account reads.

Build/lint/unit test outputs are saved by run. `gno-web-vectors-final.log` in
`../r6/` verifies the actual Gno helpers against the same integer vectors and
redemption expectations used by the TypeScript tests. The local app was not
published. Vercel settings are in `web/README.md` at the repository root.

Final captures were refreshed after funding and the successful hosted feed run.
The earlier verified captures are preserved under `first-verified-captures/`.
`natural-frozen-check.json` and `frozen-live-*.png` record actual Clarion expiry
with no fabricated price or RPC fixture. `real-transaction-read.json` verifies
the real live open through the app's browser inclusion checker.

The final client has 117 passing unit tests. The clean web-only install/build/
lint/test is in `standalone-*-final.log`; `standalone-source-manifest.json` and
`standalone-dist-match.json` verify identical source inputs and build outputs.
Adena wire fields were checked against the exact public source commit recorded
in `adena-wire-check.json`.


## Real Adena signing and balance/receipt fix — December12

The user's native Chromium/Adena run produced five successful Demo3 calls from
`g18m7y7a9kdq08k07pcv9jfa7p8s24jk4ha54yrf`, independently verified through the
official Onyx indexer. See [DEPLOYMENTS.md](../DEPLOYMENTS.md) for the exact
transactions and [adena-real](../adena-real/) for the full raw scan, real position
read, browser regressions and deployed Vercel verification. This supersedes the
earlier manual-check status; the earlier evidence remains dated as collected.
