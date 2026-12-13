# Hosted Onyx feeds and cutoff funding — December 13, 2026

Both Live and Demo are available, all four feed accounts cover projected costs
through **2026-12-22 00:00 UTC plus 20% reserve**, and two actual hosted Demo
posts are confirmed with local timers stopped. Final health check:
**2026-12-13T22:30:43.776986+00:00**, exit0. No protocol contract changes or mainnet transactions.

## Funding and the earlier 116 GNOT

The 116 GNOT transfer was correctly for Live 1. Before that transfer it held
124.278900 GNOT against a 240.153339 target: shortfall 115.874439. The previous
summary showed its **post-transfer** zero shortfall. It was not meant for Live2
and did not need reversing. Its hash remains
`mMvbpONeujynXGIg9Yc4QmkNDMCKKasEgsXtQ8+RvPc=` at1836413.

The new incoming 300 GNOT credit landed at 22:01:13 UTC, block 1840066:
`N1n18FyTol+aIiujgE3+FTHG99+seua5KKMsujVCRZ0=`.
Exact sender/recipient/amount, included bytes/hash and successful result:
[verified incoming credit](verified-faucet-credit.json).

Exact native commands/amounts were shown before signing; each transaction's hash
was saved before one broadcast. These two new transfers were verified against
actual block bytes, native message and result, including gas and zero storage:

| Transfer | Hash | Height | Gas used | Gas fee / storage GNOT |
|---|---|---:|---:|---:|
| Dev → Live2,114 GNOT | `dIVhvSPM8PJs+VuzkPMUinLsDl25LLrHlTUyGdSwpE0=` | 1840108 | 934,713 | 0.025 / 0 |
| Dev → Live3,166 GNOT | `ed21zyjyyWOFu2kf8nyeEMQfZ3pEPCr3gyZFf9e9U4s=` | 1840117 | 934,699 | 0.025 / 0 |

[Verified transfer receipts](verified-topups.json). Native transfer fees total
**0.050000 GNOT**; the 280 GNOT principal moved is account funding.

## Final bank balances and runway

All amounts below are GNOT, from the final health check. Balances exclude locked
stake/collateral and change with later scheduled posts. Each account is FUNDED,
with projected exhaustion after the cutoff and zero shortfall to the buffered
target. [Full health output](health-final.json) includes exhaustion dates,
price freshness and remaining signed-call capacity.

| Account | Onyx address | Balance | Expected cost to cutoff | Target including20% | Shortfall |
|---|---|---:|---:|---:|---:|
| imara-attester-1 | `g1ad2t233d3gqs063zq0l8ktuvz5yu3ccuz7kjdk` | 237.236800 | 195.640612 | 234.768735 | 0.000000 |
| imara-attester-2 | `g10z3eszwh5f6plc36fs4qqadv9e98vxlyx7zgun` | 235.235400 | 195.655000 | 234.786000 | 0.000000 |
| imara-attester-3 | `g1ykut7qhdk6v5jf8ze9rn6hp3v8qmdpll8xfz2p` | 283.180000 | 235.649716 | 282.779660 | 0.000000 |
| imara-dev | `g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh` | 60.600254 | 14.525000 | 17.430000 | 0.000000 |

The measured cost profile verifies 155 feed receipts over the 48 hours ending
December 13 18:00:28 UTC. Mean total post costs were 0.448717 / 0.448750 / 0.540481
GNOT for Live 1/2/3, and 0.025 for Demo. Every post's gas fee was 0.025; the remainder
was actual net storage. Forecast Live demand is floored at 54 posts/day from the
measured 450-block heartbeat; Demo remains budgeted at 72/day. Add 20% reserve.
Volatility, block rate and storage changes can alter spending; this is a
receipt-based forecast. [Original measured costs](../feed-recovery-20261213/cost-profile.json)
and [all155 verified receipts](../feed-recovery-20261213/verified-feed-receipts.json).
Health flags cost data older than48 hours rather than claiming current costs.

## Hosted proof, with local timers off

The existing dedicated Cloudflare Worker dispatches both jobs at 07/27/47 UTC.
GitHub cron 17/37/57 is configured as the hosted fallback. Live keeps its real
market-source quorum/median/outlier guard. Demo submits only pre-signed fixed $1
calls. The latest Demo threshold is 300 blocks, leaving normal 20-minute refresh
margin while skipping a 10-minute fallback duplicate. All layers enforce the
exclusive December 22 cutoff.

Both local timers are inactive/disabled, both services have no running PID:
[systemd proof](local-timers-proof-final.json). The hosted job records and actual
included transactions below establish that this computer did not submit those
refreshes. An initial manual Worker trigger tested dispatch; the subsequent
scheduled run supplied the follow-up. No local signing timer was re-enabled.

For the 22:27 cron minute, Cloudflare recorded scheduled event time
22:27:25.000 UTC and actual dispatch 22:27:25.874 UTC, returning HTTP 204.
GitHub created run 49172512658 at 22:27:26 UTC on source commit a7ef73b.
[Filtered Worker event](worker-hosted-events.jsonl) and
[completed run metadata](run-49172512658-status.json).

| Actual Demo post time UTC | GitHub run | Height | Hash | Actual cost GNOT |
|---|---|---:|---|---:|
| 2026-12-13T22:10:13.329341754Z | [49170395517](https://github.com/DrApkFile/Imara/actions/runs/49170395517) | 1840216 | `BrtP1ORB9H/DdqvP9X6yORzfVFjR4P/7WzR4sIX6868=` | 0.025000 |
| 2026-12-13T22:28:36.338382692Z | [49172512658](https://github.com/DrApkFile/Imara/actions/runs/49172512658) | 1840527 | `fuKofYytaoQjELSQ/UYxn4KvbWcGW/12W54++WhgHaw=` | 0.025000 |

[Exact Demo receipt verification](verified-hosted-demo.json). Each hash, caller,
realm, function, arguments, success, gas and storage charge was checked against
actual Onyx block bytes/results. The real previous hosted intent archive was
also read and its consumed nonce verified before the next round:
[read-only reconciliation proof](hosted-intent-reconciliation.json).

The scheduled Live round used real market data and produced these verified
Clarion Submit receipts:

| Attester | Height | Hash | Gas fee GNOT | Net storage GNOT |
|---|---:|---|---:|---:|
| `g1ad2t233d3gqs063zq0l8ktuvz5yu3ccuz7kjdk` | 1840526 | `dpmqmIQU2g6fvMnCjKvs/EOkFFtG0K8RJU9vg9L1QC4=` | 0.025000 | 0.515800 |
| `g10z3eszwh5f6plc36fs4qqadv9e98vxlyx7zgun` | 1840527 | `c9RTqfACk98ciRG8tqQ/ZEldkrLl4B6Wm5dKvFNQxAo=` | 0.025000 | 0.515800 |
| `g1ykut7qhdk6v5jf8ze9rn6hp3v8qmdpll8xfz2p` | 1840528 | `DsgWKbhALvwIKfDmhyLUpW1Yx1+a9ltjIQtiMdCNG3Y=` | 0.025000 | 0.515800 |

[Exact Live receipts](verified-hosted-live.json). Total measured hosted post
cost across the recorded Demo/Live receipts: **1.672400 GNOT**.
Skipped runs spend0; the earlier116-GNOT transfer's fee is outside this follow-up.

## Key boundary, Vercel and checks

imara-dev's private key, mnemonic, password and encrypted export stayed local.
Demo's two GitHub Secrets hold 768 fixed, zero-send Onyx Demo-call signatures.
The existing authorized Live attester keys remain in their Secrets. A separate verifier checked
every signed Demo document. Public artifacts contain intent/result metadata,
not signed batches. Hosted jobs cannot create arbitrary imara-dev signatures or
mainnet transactions. Current remaining signature capacity is in health-final.
[Operational design and stop procedure](../../briefing/HOSTED_DEMO.md).

The real deployed [Vercel Demo](https://imara-omega.vercel.app/system?instance=demo)
shows **DemoFeed · price available**, with real RPC reads:
[desktop](vercel/demo-price-desktop.png), [mobile](vercel/demo-price-mobile.png),
[assertions](vercel/verification.json).

Validation: 405 Gno tests; 238 web tests; 155 attester/operations tests plus 27 other
Python tests (mainnet 5/payments 8/GnoSwap 12/Cloudflare 2); 12 Worker tests. Gno/web
lint, web production build, Python byte compilation and both Go helper
vet checks passed. Private-wallet-value and signed-batch scans found no matching
project files. Failed/interrupted local preparation and RPC checks remain in
this directory; they were not retried transaction broadcasts.
