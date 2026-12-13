# Demo recovery and receipt-based attester funding — December 13, 2026

Later funding and hosted handover supersede the outstanding-funding/local-host
status in this dated snapshot: [current report](../hosted-feeds-20261213/README.md).

Onyx only. No protocol contract source changes or mainnet transactions. This
report supersedes the earlier cap-only funding estimate in
[judging-readiness](../judging-readiness/README.md); that dated evidence is retained.

## Verified result

The real deployed [Vercel Demo](https://imara-omega.vercel.app/system?instance=demo)
showed **DemoFeed · price available**, with no frozen or connection-error banner,
at **2026-12-13 19:04 UTC**. No wallet, mocked RPC or browser transaction was used.

- [Desktop screenshot](vercel/demo-price-desktop.png)
- [Mobile screenshot](vercel/demo-price-mobile.png)
- [Browser assertions and observations](vercel/verification.json)
- [Read-only Live/Demo health and balances, 19:02 UTC](health-latest.json)

Both oracle reads were AVAILABLE: Live had 3/3 fresh attesters (232–234 blocks
old); Demo had its one fresh post (38 blocks old), against a 900-block window.
Funding health correctly returned exit 1 because two Live accounts remain short.

## Why Demo stopped and what changed

Demo3 has **one local feeder, imara-dev**, rather than three market attesters.
Its enabled timer had not stopped firing. The 06:37 UTC command timed out with
an unknown broadcast outcome and left a durable intent. Later runs correctly
refused another signature. Reconciliation also stalled: canonical Onyx qeval
reads timed out, and the frozen gnoweb Render response omitted the stored height.
The last included Demo post before repair was at height 1821527.

The old intent was reconciled **before** signing again: the 07:04 UTC payments
package submission consumed dev account 6699 sequence 135, verified against the
public transaction's actual signature, chain and block. The unknown earlier CLI
had queried its current sequence before that submission; it could not retain a
future nonce. Dev's sequence was already 137 at recovery, and the complete feed
scan contained no later Demo call. Its old signature therefore could no longer
land. The intent was archived locally, without rebroadcast. See
[nonce proof and decision](legacy-intent-reconciled.json),
[signature verification](nonce-witness-verification.json), and the retained
[original failed run](original-20261213T063716.594308Z-160025.json).

The runner now reads the actual price/height scalars through the verified, synced
ITRocket Onyx endpoint, retries read-only requests with backoff and can fall back
to canonical Onyx. Before each broadcast it constructs the exact unsigned
document, signs offline with a pinned Onyx account/sequence, verifies the public
signature and canonical hash, then fsyncs that hash into its private intent.
Only one broadcast is attempted. An uncertain result blocks all further signing
until the exact included receipt is verified. A fresh price alone cannot clear
an unknown transaction. Receipt reconciliation can use bounded raw Onyx blocks
when the indexer is behind. Funding and Demo signing share a lock and reject
each other's unresolved intents. Failures retain a clear DEMO REFRESH FAILED log.

The installed `imara-demo-refresh.timer` is enabled and Persistent=true, at
00/20/40 minutes UTC every day through December 21. Both its date guard and
the Live bot use the exclusive **2026-12-22 00:00 UTC** cutoff, with no December
16–17 gap. The repaired scheduled runs below actually landed. Demo remains local
because imara-dev must never enter CI: **keep this host awake and online**.
User-service lingering is enabled (`Linger=yes`) so logout does not stop the
timer; its command/result are retained in `linger-enable.log`/`linger-status.txt`.
Persistent=true catches up after wake; it cannot keep a feed fresh during sleep.
Live's existing Cloudflare/GitHub automation remains independent of this host.

```sh
systemctl --user status imara-demo-refresh.timer imara-demo-refresh.service
systemctl --user list-timers imara-demo-refresh.timer
tail -n 30 ~/.local/state/imara/demo-feed/demo-feed.log
python3 scripts/attester/health.py
# Stop future Demo signing:
systemctl --user stop imara-demo-refresh.timer
```

## Actual recovery transactions

Every row was checked against included raw block bytes, SHA256, exact message,
successful block result, gas used and storage events. Full receipts and retained
RPC responses: [verified operations](verified-recovery-operations.json).

| Action | UTC | Height | Transaction hash | Gas used | Fee + storage, GNOT |
|---|---|---:|---|---:|---:|
| Manual Demo $1 refresh | 18:11 | 1836211 | `M7B4QTC4NpVO5cwTBKwAn8DF+XWIatk+RUJkCOTfnFc=` | 4,053,718 | 0.025 + 0 |
| Scheduled Demo refresh | 18:20 | 1836368 | `3baI7fNsLQHHj72DnmBSP6WNzgEuxEzIQ7LgG0Rx+tg=` | 4,053,718 | 0.025 + 0 |
| Scheduled Demo refresh | 18:40 | 1836696 | `0/1iA6gxn2/WhCY4eX/GKXLrxL3lrGHhkYM4Hpe3nuE=` | 4,053,687 | 0.025 + 0 |
| Scheduled Demo refresh | 19:00 | 1837031 | `jBDTwEdvtgp77BpD/+p7wNyuSmf5KMh69EHAj2mDF78=` | 4,053,687 | 0.025 + 0 |
| Dev → Live attester 1, 116 GNOT | 18:23 | 1836413 | `mMvbpONeujynXGIg9Yc4QmkNDMCKKasEgsXtQ8+RvPc=` | 934,699 | 0.025 + 0 |

The exact commands, amounts and caps were shown before the manual refresh and
native transfer. Recovery transaction fees total **0.125 GNOT** for these five
receipts; 116 GNOT moved between test accounts is funding, not a transaction fee.
Later automatic runs are outside this recorded recovery-operation snapshot.

## Measured last-48-hour costs

Window: **2026-12-11 18:00:28.910989 UTC → December 13 18:00:28.910989 UTC**,
through Onyx block 1836025. All **155** matching included transactions were
verified, including exact caller/function/arguments/no native send and actual
gas/storage charges/refunds. There were no included failed posts in this window.
The first collection hit HTTP 429; its failed log is retained and only public
reads were resumed with backoff. See [all 155 receipts](verified-feed-receipts.json)
and [per-account measurements](cost-profile.json).

| Signer | Successful posts | Mean gas used | Gas fee/post | Mean net storage/post | Mean total/post | Observed min–max total/post |
|---|---:|---:|---:|---:|---:|---:|
| Live 1 | 42 | 13,933,627 | 0.025000 | 0.423717 | **0.448717** | 0.335700–0.540800 |
| Live 2 | 42 | 14,075,683 | 0.025000 | 0.423750 | **0.448750** | 0.336300–0.540800 |
| Live 3 | 42 | 16,172,998 | 0.025000 | 0.515481 | **0.540481** | 0.537200–0.547200 |
| Demo / dev | 29 | 4,053,692 | 0.025000 | 0 | **0.025000** | 0.025000–0.025000 |

Amounts are GNOT; means are rounded upward to one ugnot for funding. No storage
refunds were observed. The per-run 0.625 GNOT Live cap is not treated as actual
spending. The observed rate was 28/day per Live signer. To avoid budgeting an
outage as cheap healthy operation, forecast demand is floored at **54 posts/day**,
derived from the measured block rate and 450-block heartbeat; Demo uses its full
**72/day** schedule. Daily mean costs are approximately 24.230718 / 24.232500 /
29.185974 / 1.800000 GNOT. A **20% reserve** is added to the cutoff forecast.
Market volatility, faster blocks or storage changes can exceed this forecast;
216 independent trigger opportunities/day are an outer bound, not assumed paid
posts. Skipped posts cost nothing.

## Funding snapshot and remaining human step

Bank balances below are from **19:02 UTC**, exclude staked/locked collateral,
and change as scheduled posts land. The fresh health output is authoritative.

| Account | Onyx address | Balance GNOT | Remaining posts forecast | Expected cost to cutoff | Target with 20% reserve | Shortfall to target |
|---|---|---:|---:|---:|---:|---:|
| Live 1 | `g1ad2t233d3gqs063zq0l8ktuvz5yu3ccuz7kjdk` | 239.197300 | 444 | 199.230348 | 239.076418 | 0 |
| Live 2 | `g10z3eszwh5f6plc36fs4qqadv9e98vxlyx7zgun` | 123.195900 | 444 | 199.245000 | 239.094000 | **115.898100** |
| Live 3 | `g1ykut7qhdk6v5jf8ze9rn6hp3v8qmdpll8xfz2p` | 119.343200 | 444 | 239.973564 | 287.968277 | **168.625077** |
| Demo / dev | `g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh` | 40.725254 | 591 | 14.775000 | 17.730000 | 0 |

Without the reserve, Live 2's expected-cost shortage is **76.049100 GNOT** and
Live 3's is **120.630364 GNOT**. Their measured-rate exhaustion estimates are
December 18 21:03 and December 17 21:10 UTC, respectively. Rounded reserve topups
are **116 GNOT** and **169 GNOT**, plus **0.025 GNOT** native gas each. They have
**not** been sent: the remaining local liquid test funds cannot cover them while
preserving Demo through cutoff. No faucet funding hash is claimed.

The Onyx faucet requires a human hCaptcha. Requested next step: open
[the faucet](https://faucet.gno.land), choose Onyx and request **300 test GNOT**
to the dev address above. After the confirmed incoming receipt, review refreshed
balances/shortfalls, show each exact native command/amount and send sequentially.
The dry-plan helper never signs; `--submit` is an explicit local-only action:

```sh
python3 scripts/attester/topup.py 2 --amount-ugnot 116000000
python3 scripts/attester/topup.py 3 --amount-ugnot 169000000
```

Funding health now alerts on **any** of the four accounts: SHORTFALL for expected
exhaustion before cutoff, LOW_RESERVE when only the buffer is missing (exit 1),
and UNVERIFIABLE/stale costs rather than false zero balances (exit 2). A failed
read of one account does not hide the other accounts. Refresh the public
measurement when older than 48 hours:

```sh
python3 scripts/attester/receipts.py --install-profile
python3 scripts/attester/health.py --json
```

## Validation

- Gno: **405 passing tests**, clean lint; no Gno source changes.
- Web: **238 passing tests**, clean lint and production build.
- Attester/operations Python: **137 passing tests**, including RPC retry,
  uncertain broadcast refusal, exact receipt recovery with an indexer outage,
  schedule cutoff, funding exhaustion/reserve, failed balances and stale data.
- Other Python: **27 passing tests** (mainnet 5, payments 8, GnoSwap 12,
  Cloudflare 2). Public Go hash verifier: clean `go vet`; Python byte compilation
  passed. Worker: **12 passing tests**.
- Real deployed Vercel Demo assertions passed in Chromium, desktop and mobile.

Logs, the initial failed receipt collection and the indexer-lag verification
failure are retained beside the successful checks. Private key material and
local signing documents are excluded from the repository.
