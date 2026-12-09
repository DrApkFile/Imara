# T01 — live v2, real Clarion price

Verified on Onyx (`onyx-1`), 2026-12-09. Testnet only; unaudited.

Realm: `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2`.

A manual attester run immediately preceded the open attempt. All three keys posted
fresh real market data, then Clarion returned quorum 3 and `ok=true`. The bot exited
nonzero only after verification, with its intended low-runway alarm for keys 2 and 3.
[Raw source quotes and submissions](r6/manual-oracle-before-open.log).
The initial pre-signing balance query timed out; no OpenTrove broadcast occurred in
that attempt. Its failed observations are retained. The retry used the same still-fresh
on-chain price and did not substitute any price.

| Field | Verified value |
|---|---|
| Price | $0.03756539 / GNOT (3,756,539, eight decimals) |
| Collateral | 133.633646 GNOT |
| Borrow received | 2 IMD |
| Borrowing fee | 0.01 IMD |
| Liquidation reserve | 0.5 IMD |
| Total debt / IMD supply | 2.51 IMD |
| Collateral ratio at open | 200.00% (20,000 bps, contract rounding) |
| Native bank / assigned | 133.633646 / 133.633646 GNOT |
| Unassigned dust | 0 |
| Height | 1733503 |
| OpenTrove transaction | `o+YBf1zk23Rau5lH40xpSHYR05D0qhs4JpoUekXrj3A=` |

The owner has 2 IMD and needs 2.01 IMD to close (including the borrowing fee);
the trove page correctly shows the 0.01 IMD gap. This proof intentionally leaves
one small live v2 trove open, as requested. Full open/adjust/close acceptance is
also rerun on demo3 and covered by local v2 tests.

[Verified readbacks and transaction output](r6/live-v2/T01/balance-read-retry/result.json).
The first immutable v1 deployment and its 500 GNOT trove remain untouched; v2
replaces its higher minimums for a judge using one 300 GNOT faucet claim.
