# T05 DEMO proof

After the actual 900-block freshness window, a real included Borrow transaction reverted with ERR_ORACLE_UNAVAILABLE and changed no debt, collateral or supply. Repay still worked while frozen.

Realm: `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/demo2`.

| Function | Height | Transaction hash |
|---|---:|---|
| Borrow | 1731121 | `Y03KqYxhzHEia5mZJr2eQ6mp54xqnUsrMbv8gdt8/0c=` |
| Repay | 1731123 | `a4v1NeH+zxIOzcGDmIgcTKjR/wwJsptboLmHQbrjHTA=` |
| SetDemoPrice | 1731125 | `cgdDO3UqQ19fIELR/grpi+Ey3DJ/KNWhbrkW6qetzR4=` |

Price-setting transaction: `RDXpJ4qwyETfClYEygHMK98EkiUUY2roT35zX3QyK28=` at height 1730205.
First stale height: 1731106.

Verified readbacks, assertions and raw outputs: `review/demo2/T05/`.
This instance uses a clearly labelled deployer-set DemoFeed. No Clarion prices are changed.
