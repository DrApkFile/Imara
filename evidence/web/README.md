# Web verification evidence

The eight desktop captures `live-{borrow,earn,redeem,system}.png` and
`demo-{borrow,earn,redeem,system}.png` show the actual deployed v2/demo3 realms.
`browser-check.json` records their timestamps, visible text and zero page errors.
`mobile-demo-borrow.png` and `mobile-live-system.png` verify a 390 px viewport with
no horizontal overflow. `rpc-error-state.png` intentionally blocks the RPC to
verify error handling and disabled actions. Initial screenshots/logs and failed
browser-command attempts are retained alongside the successful run.

The connected-account captures use a read-only Adena shim selecting the real public
imara-dev address. **Every balance, price, debt, fee and share value is read from
Onyx or calculated from those reads.** The shim's DoContract always throws, so
browser QA cannot sign or broadcast. No wallet keys or mnemonics were loaded in
Chromium. Real signed protocol operations are recorded separately in T01-live-v2
and M6-demo3 evidence; real Adena extension signing remains an owner browser check.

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
in `adena-wire-check.json`. No Vercel login or deployment was run.
