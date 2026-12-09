# Reviewed demo2 deployment and proofs

Realm: `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/demo2`.
Testnet only, unaudited; labelled deployer-set DemoFeed.

Addpkg: `cAO67+qXJ+t7in+JN1YMx9dpOCoKkuwMGfGFvxbErr8=` at height 1729731.
Live v1 addpkg: `bwDPXtJVHL3FAZQ9ImqtcAqC/L2v1VfOOZUKh6JbLjk=` at 1729744.

- [T01: Open, adjust, repay and close](T01-demo2.md): Open, add collateral, borrow, repay, withdraw and close succeeded. Close returned 30 GNOT; remaining supply equals the second trove debt.
- [T02: SP offset, reserve and collateral payouts](T02-demo2.md): 25 IMD deposited; SP burned the full 22.1 IMD debt and retained 2.9 IMD. Liquidator received 2 IMD plus 0.2 GNOT. SP depositor claimed 39.8 GNOT.
- [T03: Dollar redemption and SP fee](T03-demo2.md): 10 IMD burned at DemoFeed $1/GNOT; redeemer received 9.95 GNOT, worth $9.95 at that price. The 0.05 GNOT fee was credited to and claimed by the SP depositor.
- [T04: Savings shares and fee accrual](T04-savings-demo2.md): 5 IMD savings deposit minted sIMD shares. Borrowing 1 IMD accrued 0.005 IMD to savers and increased the share price. The savings page shows the realised-rate history gate.
- [T05: Real 900-block staleness, frozen borrow and repayment](T05-demo2.md): After the actual 900-block freshness window, a real included Borrow transaction reverted with ERR_ORACLE_UNAVAILABLE and changed no debt, collateral or supply. Repay still worked while frozen.

T02's RPC timed out after broadcasting DepositSP. The included transaction was
identified from block 1729766 and its successful result; no duplicate deposit was sent.
T04's local keybase lock failed before signing; after verifying the original fee counter,
the borrow was resumed serially. Original failures and reconciliation evidence are retained.

T05: price set at 1730205; first stale height 1731106. Actual included borrow rejection
at 1731121, repayment at 1731123, price restoration at 1731125. No clock manipulation.

Live proof: [T01-live](T01-live.md), real Clarion price and 500 GNOT collateral.
Relevant deployed R1–R5 source files in both realms were read back and matched locally;
SHA256 results: `review/deploy/deployed-source-check.json`.

Local validation: `gno test ./gno/...`, `gno lint ./gno/...`, and 23 Python bot tests pass.
Logs are in `review/deploy/`. Earlier demo evidence and failed validation attempts remain.
