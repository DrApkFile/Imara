# Onyx rehearsal: proposed caps before broadcast

Testnet only, chain onyx-1; no mainnet transaction. Required imara-dev reserve:
100 GNOT liquid after locked collateral and actual costs. Read bank balance before
starting; refuse any next step that would breach the reserve at its maximum cap.
Current planning snapshot: 220.785754 GNOT (see onyx-balances-before.json).

Separate immutable paths:
- oracle: gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/rehearsal/oracle/v1
- protocol: gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/rehearsal/protocol/v1

Oracle deployment: gas wanted20M, fee0.025 GNOT, max storage2 GNOT.
Protocol deployment: gas wanted200M, fee0.25 GNOT, max storage20 GNOT.
Mathx already deployed on Onyx; use that same dependency. Measure new oracle and
protocol gas and storage from confirmed receipts, not these maximum allowances.

Fund the three separate rehearsal signer addresses with 0.25 GNOT each from
imara-dev (total0.75). Each MsgSend requests2M gas and 0.0025 GNOT fee; no storage
deposit field applies to MsgSend. Mainnet signers receive nothing in this task.

Each real market oracle post:20M gas,0.025 GNOT fee, max0.1 GNOT storage.
All quote freshness, identity and two-provider consensus checks are shared with
the existing market collector; no hand-entered price. Mainnet mode plans only.

After measuring actual deploy costs, open a 2 IMD trove with 100 GNOT collateral
only if the freshly read price validates MCR and imara-dev keeps100 GNOT liquid.
Deposit0.5 IMD to SP; deposit0.5 IMD to Savings; withdraw the resulting shares;
redeem0.01 IMD so the remaining net debt is exactly 2 IMD (no dust). Each protocol
call:30M gas,0.0375 GNOT fee, max1 GNOT storage. Commands/amounts are shown before
broadcast. Reduce the OpenTrove storage cap after measuring actual remaining
balance if its conservative bound would break the100 GNOT reserve.

Unknown broadcast outcomes are retained as pending local intents and never
retried automatically. Query the chain/indexer and reconcile before another send.
