# T01 live proof

Live realm: `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v1`. Testnet only, unaudited.

Opened one trove with 500 GNOT collateral and 10 IMD requested. Debt is 12.05 IMD
including 0.05 IMD borrow fee and 2 IMD reserve. The real Clarion adapter reported
0.0377237 USD/GNOT, available with quorum; no DemoFeed or saved price.
ICR at the recorded price: 15652 bps (MCR 15000).

Transaction: `xk2jn/AOJ65IC+yuj6WewqNSHjKn9WgChlvUZlLkWBQ=` at height 1730304.

Readbacks verify total supply = debt = 12,050,000 micro-IMD; borrower balance
10,000,000 micro-IMD; native custody = assigned collateral = 500,000,000ugnot.
Raw transactions, oracle output and assertions: `review/live/T01-live/reserve-capped/`.
