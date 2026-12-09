> Historical measurements and earlier proposal. The user superseded the 250 GNOT target
> and three-day guard. Current target is 150 GNOT with a one-day warning after submission;
> see [final funding report](../../R0-funding-final.md) for actual balances and shortfall.

# R0 operating budget — funding awaiting confirmation

No transfers have been broadcast. Queries and Submit probes are real; raw transactions
and failures remain beside this file. The bot now uses 25,000ugnot gas fee at 20M
requested gas (19,999 rejected; 20,000 accepted). This is the minimum at that gas
limit, not a claim about every possible gas limit. Observed gas use is below 14M;
retaining 20M leaves execution headroom as Clarion history grows.

| Probe fee (ugnot) | Gas used | Storage deposit (ugnot) | Total (ugnot) |
|---:|---:|---:|---:|
| 100,000 | 12,920,788 | 512,200 | 612,200 |
| 20,000 | 12,940,564 | 512,800 | 532,800 |
| 25,000 | 13,713,643 | 512,200 | 537,200 |

Clarion's Submit adds a sample and an aggregate price snapshot. `prune` removes samples
beyond the latest 512 per symbol. Its snapshots tree has no prune. Source retained in
`evidence/spikes/L3-clarion-source.log` (Submit/prune). Gno's processStorageDeposit
refunds a net storage decrease proportionally to the caller releasing it, or the fee
collector if native transfers are restricted. Merely pruning a sample does not guarantee
a net decrease: a new sample, snapshot, and tree updates occur in the same transaction.
No refund was observed in these probes; no refund is counted in this budget.

| Interval | Calls/day/key | Gas/day GNOT | Storage/day at 512,800ugnot | Total/day | Budget/day at 600,000ugnot storage |
|---:|---:|---:|---:|---:|---:|
| 20 min | 72 | 1.8 | 36.9216 | 38.7216 | 45 |
| 30 min | 48 | 1.2 | 24.6144 | 25.8144 | 30 |
| 45 min | 32 | 0.8 | 16.4096 | 17.2096 | 20 |

Freshness is 900 blocks (~57 minutes at the measured 3.82s/block), so 45 minutes
leaves little delay allowance. GitHub scheduling can be late; these are cost estimates,
not an uptime guarantee.

Manual only before December 17. Scheduled window is [2026-12-17 00:00 UTC,
2026-12-22 00:00 UTC), every 30 minutes, then manual again. Five days × 48 = 240
submissions per key: 129.072 GNOT using the largest measured storage deposit,
150 GNOT budgeted. Add 0.625 GNOT per manual run per key (1.875 across all keys).
Because the bot refuses balances below three days (90 GNOT), start with 240 GNOT
per key, plus manual-run allowance, to avoid triggering the guard before the window ends.
Targeting 250 GNOT per key covers 16 manual runs, five continuous days, and a 90 GNOT
closing reserve. Total target liquid balance: 750 GNOT; budgeted spend: 480 GNOT
including 16 manual runs per key. Storage is locked capital, not all irrecoverable gas.

Latest balance query: balances-after-probes.json. Attesters total 230.698 GNOT;
imara-dev 160.3164 GNOT, of which 100 is reserved. Target shortfall is
750 - 230.698 - 60.3164 = 458.9856 GNOT, before transfer gas. A 500 GNOT faucet
top-up to imara-dev covers this with margin. No claim has been requested by the agent.

Faucet UI at https://faucet.gno.land currently offers 100/200/300 GNOT and captcha.
Its backend rejected a read-only checkClaim request with `invalid captcha request`.
The checked Gno source default captcha throttle is one minute per IP
(contribs/gnofaucet/throttle.go), configurable at deployment; this is NOT verified
live policy or a per-address eligibility result for either attester 1 or imara-dev.
The live cooldown for both addresses remains unavailable without the captcha-backed UI.
Do not assume the two addresses can each claim simultaneously from one IP.

Exact proposed commands and amounts are in funding-plan.sh (not executed). After a
500 GNOT faucet top-up and these three transfers, imara-dev retains 140.9394 GNOT;
all three attesters hold 250 GNOT. Re-query balances and recalculate before execution.
This funds the feed only. Demo proof collateral, immutable package storage, transaction
fees and a live trove need a separate budget. At 3,776,942 price units, 10 IMD requested
means 12.05 IMD debt and approximately 478.561 GNOT minimum collateral at 150% MCR.
550 GNOT would provide a modest margin at that observed price; recalculate using the
actual fresh Clarion price at execution. No exact live funding need is claimed before that.
