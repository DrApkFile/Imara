# T05 DEMO proof

After the actual 900-block freshness window, a real included Borrow transaction reverted with ERR_ORACLE_UNAVAILABLE and changed no debt, collateral or supply. Repay still worked while frozen.

Realm: `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/demo`.

| Function | Height | Transaction hash |
|---|---:|---|
| Borrow | 1725434 | `dqKr4vfLJ5+wxLEiMD4RHaYq/5hCeLdVoPrN9JocAFE=` |
| Repay | 1725436 | `DzlxKen1GVG0BhqpGOV+tQZS2TvJ5D6i5pTmOo8EEYw=` |
| SetDemoPrice | 1725438 | `qfpefsf6cg71wVAscWZYwrgej3kjTeOEhsw/2vorNqw=` |

Price-setting transaction: `Sm7DL/8u3BQqEYvmqF+Bbow9O0Wm9z8tZXu1CwOpoVw=` at height 1724515.
First stale height: 1725416.

Verified readbacks, assertions and raw outputs: `m6/demo/T05/`.
This instance uses a clearly labelled deployer-set DemoFeed. No Clarion prices are changed.
