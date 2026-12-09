# M6 — demo3 deployment and acceptance

Verified on Onyx (`onyx-1`), 2026-12-09. Testnet only; unaudited.

**Status: T01–T05 pass.**

Realm: `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/demo3`.
Live counterpart: `imara/v2`, reading Clarion. Demo3 uses only a clearly labelled
deployer-set DemoFeed; no synthetic prices were posted to Clarion.

| Deployment | Height | Transaction |
|---|---:|---|
| v2 | 1733352 | `GC6HR1tXnnGxUcpY5h/KqO9Da1+hlubDfBWzyOS9Dwc=` |
| demo3 | 1733366 | `9yBhnh7nq9F11XlGoUBcGZjh1fKZe19LgHQGW1Cz5ak=` |

Both realms activated. All **34 non-test source files** match the deployed
qfile bytes exactly: [source verification](r6/deployed-source-check.json).
v1 remains the first immutable deployment and retains its 500 GNOT trove.
v2/demo3 lower minimum net debt to 2 IMD and reserve to 0.5 IMD.

| ID | Verified behavior | Evidence |
|---|---|---|
| T01 | Open, add collateral, borrow, repay, withdraw and close succeeded. Close returned 30 GNOT; remaining supply equals the second trove debt. | [T01](T01-demo3.md) |
| T02 | 25 IMD deposited; SP burned the full 20.6 IMD debt and retained 4.4 IMD. Liquidator received 0.5 IMD plus 0.2 GNOT. SP depositor claimed 39.8 GNOT. | [T02](T02-demo3.md) |
| T03 | 10 IMD burned at DemoFeed $1/GNOT; redeemer received 9.95 GNOT, worth $9.95 at that price. The 0.05 GNOT fee was credited to and claimed by the SP depositor. | [T03](T03-demo3.md) |
| T04 | 5 IMD savings deposit minted sIMD shares. Borrowing 1 IMD accrued 0.005 IMD to savers and increased the share price. The savings page shows the realised-rate history gate. | [T04](T04-savings-demo3.md) |
| T05 | After the actual 900-block freshness window, a real included Borrow transaction reverted with ERR_ORACLE_UNAVAILABLE and changed no debt, collateral or supply. Repay still worked while frozen. | [T05](T05-demo3.md) |

PRD T04 denotes the SP reference model. That model passed separately in both
v2 and demo3 with seed 73981: **100 operations, 16 liquidations**, entitlements
bounded by custody and tolerance at most one base unit per operation. Its actual
output is in [T04 reference-model log](r6/T04-reference-model.log). The on-chain
T04 savings proof above is additional evidence, keeping the historical naming.

T01 fully opens, adjusts and closes the first demo trove. T02 offsets the target’s
full 20.6 IMD debt, paying its existing 0.5 IMD reserve and 0.2 GNOT bonus to
the liquidator; the depositor claims 39.8 GNOT. T03 redeems 10 IMD for 9.95 GNOT
at the labelled $1 DemoFeed price and claims the 0.05 GNOT SP fee. T04 deposits
5 IMD savings and verifies a fresh 0.005 IMD borrowing fee raises the share price.

The first SetDemoPrice command timed out after submission. It was found in block
1733482, verified successful and never broadcast again. Hash
`PQeCN7+aKAyMOI+/JGdtb2SiicU6PkVsGjgg0nIAHtU=`. Failed output, block bytes,
successful events and resumed proof are retained in `r6/`.

Contract suite and lint pass, including the shared Gno/TypeScript arithmetic
vectors: [tests](r6/contracts-final.log), [lint](r6/contracts-final-lint.log).
The separate [live v2 proof](T01-live-v2.md) verifies real Clarion pricing.
Final balances and funding shortfall: [funding report](R0-funding-final.md).
