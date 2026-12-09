# T05 DEMO proof

After the actual 900-block freshness window, a real included Borrow transaction reverted with ERR_ORACLE_UNAVAILABLE and changed no debt, collateral or supply. Repay still worked while frozen.

Realm: `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/demo3`.

| Function | Height | Transaction hash |
|---|---:|---|
| Borrow | 1734514 | `VGZ5/zOjYAy2tn8QFXfimRPhL9XMYPAyDHqPvsTSTvU=` |
| Repay | 1734517 | `WT/eaVjN5RYV6s8CimdB+Ve3NrCtTBviAkFl00+m/s0=` |
| SetDemoPrice | 1734520 | `rnEGe7jzBqwJad2KEoZ5f/Ss/MRzl471AOpjL++YRLY=` |

Price-setting transaction: `5njSFzdEjc8Psa6ZQ6GL25Nru4MnYyS7B4sUnrJC91M=` at height 1733580.
First stale height: 1734481.

Verified readbacks, assertions and raw outputs: `r6/demo3/T05/`.
This instance uses a clearly labelled deployer-set DemoFeed. No Clarion prices are changed.
