# DEMO deployment and acceptance verification

2026-12-09T02:43:47.705772+00:00

DEMO: https://onyx.testnets.gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/demo .
Deployment tx: `FhFhS7WZ0Hj0JPQet80M4ClDNX3DotTkl6bev/qwcwo=` at height 1724388.
Mathx was reused at its already-deployed final v1 path; no live protocol instance was deployed.

| Acceptance | Verified result |
|---|---|
| T01 | Open, add collateral, borrow, repay, withdraw and close succeeded. Close returned 30 GNOT; remaining supply equals the second trove debt. |
| T02 | 25 IMD deposited; SP burned the full 22.1 IMD debt and retained 2.9 IMD. Liquidator received 2 IMD plus 0.2 GNOT. SP depositor claimed 39.8 GNOT. |
| T03 | 10 IMD burned at DemoFeed $1/GNOT; redeemer received 9.95 GNOT, worth $9.95 at that price. The 0.05 GNOT fee was credited to and claimed by the SP depositor. |
| T04 | 5 IMD savings deposit minted sIMD shares. Borrowing 1 IMD accrued 0.005 IMD to savers and increased the share price. The savings page shows the realised-rate history gate. |
| T05 | After the actual 900-block freshness window, a real included Borrow transaction reverted with ERR_ORACLE_UNAVAILABLE and changed no debt, collateral or supply. Repay still worked while frozen. |

Individual summaries and every transaction hash: T01-demo.md, T02-demo.md, T03-demo.md,
T04-savings-demo.md and T05-demo.md. Raw commands and readbacks are under m6/demo/.
The failed pre-broadcast account query during the first T01 attempt is preserved.

The real stale-price window started at height 1724515; first stale height 1725416.
The stale Borrow is a real included failed transaction. Repay worked while frozen;
the DEMO price was then restored. No clock override or fake Clarion price was used.

GitHub manual verification using the user-updated Secrets succeeded:
https://github.com/DrApkFile/Imara/actions/runs/48212029200 .
Current oracle readback:

```text
(3778543 int64)
(3 int)
(true bool)
```

Final independent metadata query confirms the live realm path is **absent**. It remains
withheld for the user-requested code review. Final readbacks: `evidence/m6/final-readbacks/20261209T024341Z`.

`gno test -v ./gno/...` passed (87 executions, including both live-source and generated
DEMO configurations). Attester safeguards: 15 passed. Logs: m6/final-contracts-tests.log
and m6/final-attester-tests.log. Source fingerprints: m6/verification-status.json.
