# Demo timer recovery — December13, 2026 (WAT)

## What stopped useful refreshes

Both local timers were enabled and active/waiting at the initial check. An
inactive oneshot service between runs is expected; neither timer was disabled.

1. The laptop suspended December12 **16:35:53–20:19:35 UTC**, nearly four hours.
   Persistent=true fired the missed invocation on wake, which failed DNS/RPC
   reads. The user had stopped npm/Vite, not these timers.
2. Later runs repeatedly hit the public Onyx RPC's account-read timeout before
   signing/broadcast. Some status responses also caused syncing refusals.
3. The23:20 UTC refresh reached `broadcast_tx_commit`, then timed out. Its
   pending intent correctly prevented another transaction. At23:40 the timer
   observed the newer fixed-$1 Demo height1817211 and cleared the intent
   read-only, without resubmitting. The successful reconciliation record is
   retained in `reconciled-prior.json`. An independent `--reconcile` at23:44
   found **no pending intent** before the requested new refresh.

Exact initial systemctl status, last30 combined journal lines, last30 feed-log
lines, suspend journal and recent private-run records (with secret-redacted
public CLI output) are retained here. The direct attempt to fetch the earlier
transaction's block timed out too; no hash is invented for that uncertain
response. The verified stored Demo price/height is the retained reconciliation
evidence, not a guessed transaction receipt.

## Requested refresh

The exact fixed Demo3 command was shown before execution: onyx-1 only,
SetDemoPrice100000000,20M gas wanted,25000ugnot gas fee,10000ugnot maximum
storage deposit, **0.035 GNOT maximum**, no attached funds. imara-dev was
unlocked through the existing private local stdin runner; no password or key
was displayed/uploaded. No manual Clarion price or mainnet call was made.

Confirmed at **1817553**, gas used **4,053,687**, hash
`MoFyBrEXiFb2ju0HUye81R2L9MUxw85aCi7XtAdy33E=`.
The receipt contains the fixed-$1 demo_price event and successful readback.
The offered gas fee is0.025 GNOT; total storage/bank debit was not independently
measured during this task, so no zero-storage invoice is claimed.
`refresh-receipt.json` retains the actual receipt and command.

At23:55:44 UTC the new health script verified both feeds at1817726:

| Instance | State | Sample age (blocks) | Fresh count | Window |
|---|---|---:|---:|---:|
|Live|AVAILABLE|719–721|3/3 attesters|900|
|Demo|AVAILABLE|173|1/1 DemoFeed post|900|

These are timestamped observations, not an uptime guarantee. Complete success
is `health-retry.json`; failed reads remain in the other health logs.

## Vercel verification result

Actual headless Chromium checked `https://imara-omega.vercel.app/system?instance=demo`
without RPC fixtures, wallet connection or transactions. The public Vercel
checks repeatedly encountered RPC read timeouts. They displayed **DemoFeed ·
connection unavailable**, with an OraclePrice timeout and the Retry control;
they did **not** establish the requested `DemoFeed · price available` UI check.

The failed screenshots, page text and assertion results are retained in
`vercel/`, `vercel-retry/`, `vercel-final/` and `vercel-recovered/`.
An early retry targeted the disabled global Refresh button while other reads
were still loading; the final helper uses the available connection-error Retry
button and makes up to3 read-only attempts. Its final check still timed out.
Do not describe these captures as a passing UI price verification. The chain
refresh is confirmed independently above; public RPC availability remains an
operating limitation.

## Changes and real scheduled-run observation

- RPC reads, JSON-RPC errors, official-indexer reads and render readback retry
  up to3 times with2/4-second backoff. Final failures retain the request/reason
  in **DEMO REFRESH FAILED**. Syncing responses are re-read; boolean/string
  false are accepted, and a wrong chain never falls back into authorization.
- gnokey's extra account lookup may fail even after status succeeded. Only the
  explicit `query account` stack frame before signing/broadcast may retry3
  times. A broadcast trace, hash, positive height, timeout or unknown outcome
  retains the intent and never retries submission. Posting-window checks run
  before each attempt, and all saved CLI outputs redact the unlock password.
- Confirmed delayed readback retries reads without resubmitting. A stale prior
  fixed-$1 write can be reconciled using stored height/value, without signing
  in that invocation; a changed price does not clear an unresolved intent.
- The installed service timeout is10 minutes for these bounded operations,
  within the20-minute cadence. The lock, Persistent=true, stop/fallback
  dates and0.035-GNOT per-invocation cap remain. No systemd restart loop.

The **00:00 UTC scheduled run exercised the installed code**: all3 RPC status
attempts timed out, an explicitly logged fresh official-indexer Onyx header
passed, then all3 gnokey account reads failed before broadcast. It finished
00:04:08 with **no transaction sent and no pending intent**. The failure was
logged clearly; the timer remained enabled for its next slot. Raw record:
`scheduled-retry-run.json`; journal: `journal-retries.log` and final status.
This demonstrates safe bounded failure through a continuing outage, not that
three retries can guarantee price freshness through arbitrary downtime.

## Run before judging

```sh
python3 scripts/attester/health.py
python3 scripts/attester/health.py --json
```

Read-only, fixed Onyx sources, no key files/signing. Live and Demo are reported
independently with real block ages and fresh counts, including expired Demo
height. Exit0: both available. Exit1: verified oracle frozen/unset. Exit2:
required RPC/read unavailable or inconsistent. RPC failures never become a
false frozen claim. No key or new Secret/signing workflow was added to GitHub.

Validation: **106 attester/health Python tests**, **379 Gno tests**, **5 mainnet
preparation tests**, and web lint passed. Production web/contract source was
not changed by this task. Failed health/UI runs and the corrected test-fixture
failure are preserved. Secret scanning compares against private local values
without displaying them.

The user pulled other-agent commits through7716e62 during this task. Their
README/JUDGING, license, local rehearsal, staging/deploy and mainnet runbook
changes are preserved. Attester tests and the updated5-case preparation suite
were rerun on that tree; Gno sources did not change in the pull.
