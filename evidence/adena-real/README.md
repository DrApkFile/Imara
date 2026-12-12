# Real Adena signing, account reads and receipts

2026-12-12. Onyx only. User address:
`g18m7y7a9kdq08k07pcv9jfa7p8s24jk4ha54yrf`.

The user reports five native Chromium/Adena actions on the hosted Demo3. A full
scan of the official Onyx indexer found all five and the earlier incoming
100-GNOT funding transaction. The scan covers87,427 indexed transactions from
genesis through1798961; it validates actual message fields client-side, because
an initial indexer nested-field filter also returned unrelated transactions.
Each matched raw Amino transaction hashes to its indexed transaction hash.
`full-wallet-scan.json` preserves message, args, send, success, block, index,
result and raw transaction. The five outgoing actions are recorded as
**real Adena signing — verified** in [DEPLOYMENTS.md](../DEPLOYMENTS.md).

Observed state:7 GNOT collateral,3.515 IMD debt,3.015 needed to close,
1.999999 liquid IMD,1.015001 shortfall. DepositSavings1 IMD minted709528 sIMD;
withdrawing all returned999999 micro-IMD. A separate1 IMD went to SP.
`position-render-accept.txt` is the official gnoweb raw markdown read.

The web's separate `vm/qeval` `BalanceOf(address(...))` call timed out on the
public RPC; status/health/account reads also timed out. Evidence retains GET,
POST, IPv4 and IPv6 diagnostics. The official gnoweb position render worked.
The fix reads the already-deployed `:trove/address` Render once for position,
IMD, close requirement and surplus, through a fixed no-store Vercel read API.
It requests raw markdown, validates the owner, parses fields independently and
shows the read source. Optional RPC read failures do not erase these values.
Native RPC tx indexing is disabled, so confirmation verifies the exact hash
and success through the official Onyx indexer, then waits for a later block.

Receipts show action, amount, state, returned hash (also on failure), copy and
Onyx GnoScan link. Recent activity keeps at most30 public records per connected
address locally. It identifies browser-local history; no keys are stored and
older transactions are not fabricated into that history.

Validation logs:

- `lint.log`, `build.log`, `unit.log`: lint/build and182 web tests.
- `gno-tests.log`:243 actual Gno test passes, before commit.
- `browser-{chromium,firefox,webkit}.json` and logs: isolated UI scenarios for
  fresh zero balances, independent reads, persistence, delayed injection,
  address changes/disconnect, post-tx height/refresh, successful and failed
  receipts, hash copy/explorer and activity reload. Signing responses in these
  regression tests are explicit fixtures; on-chain proof is the user's five
  transactions above.
- `local-real/`: real gnoweb position reads through the local app, desktop and
  mobile; public-address selection has no signing capability.
- `vercel/`: production verification and screenshots after deployment, with
  unmodified real Onyx reads for the user's public address.
- Initial failed checks remain named `*-initial*`, `*-failed*` or in the raw
  diagnostics. WebKit needs the Ubuntu runtime libraries already extracted
  under `/tmp/imara-webkit-libs` on this Arch host; a temporary launch wrapper
  supplies them without changing installed system libraries.
- `secret-scan.json`: changed files checked against local mnemonic/passphrase
  values, with no matches; only counts and matching filenames are reported.


Production verification caught an initial500 on `/api/position`: the serverless
entry imported the browser's extensionless `src/config`, which the native Node
ESM resolver cannot resolve. `serverless-import-initial.log` reproduces that
module-load failure; `serverless-import-fixed.log` shows the corrected standalone
entry loading. Fixed public realms are checked for exact parity with the client
configuration for both Live and Demo, and a child-Node regression test exercises
the production resolver. The initial500 response and browser launch timeouts
under host memory pressure are retained alongside the later successful checks.


Final production proof: all13 UI scenarios passed in each Chromium/Firefox/WebKit
against Vercel. `vercel/verification.json` independently asserts a fresh DemoFeed,
GNOT$1, correct real balance/shortfall and silent address restore, with zero
broadcasts. The earlier frozen snapshots remain in `vercel-frozen/`. An incremental
scan in `wallet-scan-update.json` checks306 newer indexed transactions with no
additional address matches, completing address history through1800028.
The Live market recovery screenshots are under `../oracle-robustness/recovery-vercel/`.


The resumed09:31 UTC production check in `vercel-resumed/` again passed with
fresh fixed-$1 DemoFeed and the same real user balance/shortfall. Final complete
raw-byte address-history update: `wallet-scan-final.json`,669 additional indexed
transactions, no new match, through1803101. Total checked88,402.
