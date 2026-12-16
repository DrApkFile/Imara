# Design choices and roadmap

Imara's first product version uses the immutable `imara/v2` protocol path on
Onyx. The mainnet variant is live on `gnoland-1` at [`imara/v2`](https://gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2) since 2026-12-16 ([deploy record](../evidence/mainnet-deploy/README.md)). “Next version” below means
a new, separately reviewed deployment; it cannot change an existing realm.

| Choice | Why | What's next |
|---|---|---|
| Three oracle attesters | Onyx uses Clarion's stake-weighted median with **three fresh attesters required**. The Imara team operates all three today; three keys are not three independent operators. The prepared mainnet oracle has three fixed addresses, takes the middle of three fresh prices, and accepts a **2-of-3 quorum** (with two, it uses their integer midpoint). Samples expire after 900 blocks. The bot independently requires at least two fresh market providers to agree within 3%, after attempting CoinGecko, CoinMarketCap and Kraken. Provider consensus and signer quorum are different checks. | Recruit independent operators with separate infrastructure and market-source review. **Mainnet membership cannot change through parameters:** addresses and quorum are code constants with no setter. Independent operators would need to control the designated keys from inception, or join a newly deployed oracle/protocol path after review; existing private keys should not be shared. Onyx Clarion permits independent operators to join without an Imara code change: fund a separate Onyx key, call Clarion `Stake` with its current minimum (10 test GNOT at the recorded check), then run a market-only `Submit` bot. This grows its eligible set through staking, not an Imara membership parameter; read its live parameters and slashing rules first. Joining Clarion does not add an address to the fixed mainnet oracle. |
| Stale price pauses liquidations | A stale or missing price must not liquidate a borrower at an obsolete valuation. Borrowing, collateral withdrawal and redemption also require a fresh price. Repay, add collateral, close, Stability Pool and Savings remain available. An RPC outage is a read failure, not proof that the oracle is frozen. | Improve source/operator independence and monitoring. Staleness protection trades bad-price liquidation risk for delayed liquidation and possible bad debt during an outage; it does not guarantee solvency. |
| Minimum collateral ratio of **150%** | A new chain and a thin oracle justify a larger collateral buffer. The associated **roughly $1.50 upper peg bound** is a loose economic arbitrage bound, following the minimum-collateral argument in Liquity, **not a hard price cap or the $1 target**. Fees, reserve, minimum debt, liquidity and the ability to open a trove affect actual arbitrage. Redemption targets $1 of GNOT per IMD before the 0.5% redemption fee, subject to fresh prices, eligible troves and the system-ratio guard. | Measure liquidity and volatility before considering a different ratio on a new deployment. Do not lower the buffer to improve marketing claims about the peg. |
| Flat fees; no recovery mode | A one-time 0.5% borrowing fee and 0.5% redemption fee keep the first version easier to inspect. There is no interest accrual and no special recovery-mode liquidation regime. Redemption already refuses when system collateral ratio is below 150%. Flat fees do not adapt to heavy redemption demand. | Dynamic fees and recovery mode are **future v2 product-design work**, with simulations, invariant tests and review first; the already deployed `/v2` package will retain its present rules. |
| No redemption grace period | Eligible troves can be redeemed immediately. This supports redemption arbitrage from launch without an extra time-dependent exemption. Borrowers should expect redemption exposure even just after opening. | Evaluate a grace period only alongside its effects on peg support, lowest-ratio ordering and griefing. No grace period is promised for existing positions. |
| No administrative pause | Live Imara has no pause key, admin parameter setters or upgrade switch. Availability failures are governed by explicit oracle checks, not an operator's discretionary pause. Demo's separate price setter is not Live governance. | Monitoring, private disclosure and opt-in migration to a new immutable path if needed. A code bug cannot be repaired or paused in place. |
| Unaudited; small mainnet amounts until review | Local tests and real Onyx transactions establish specific behavior, not audit assurance. Mainnet GNOT has real value and may be lost through bugs, oracle failures, poor liquidity or chain disruption. | Obtain an independent security review before encouraging larger amounts. Until then use only small amounts you can afford to lose; there is no enforced deposit cap and no promised recovery or reimbursement. See [SECURITY.md](../SECURITY.md). |

**The mainnet attester set is fixed in v1. Independent attesters join through a v2 upgrade:** a reviewed new oracle/protocol deployment with their own keys and opt-in migration. This is not a parameter change or an in-place upgrade; existing v1 membership and rules remain unchanged.

Implementation references:

- [Live oracle adapter](../gno/r/imara/v2/oracle.gno),
  [protocol parameters](../gno/r/imara/v2/params.gno) and
  [redemption checks](../gno/r/imara/v2/redeem.gno).
- [Prepared mainnet oracle](../gno/r/imara/oracle/oracle.gno) and its
  [fixed membership](../gno/r/imara/oracle/config.gno).
- [Clarion source and live parameter research](../evidence/M5-preparation.md):
  anyone meeting its staking rules can submit; membership is not an Imara
  protocol parameter. Clarion's own rule-governance API is external to Imara.
- [Liquity's price-floor/ceiling explanation](https://docs.liquity.org/liquity-v1/faq/lusd-redemptions)
  explains the economic minimum-collateral argument; its 110% parameter is not
  Imara's 150% parameter.

The [deployment evidence](../evidence/DEPLOYMENTS.md) distinguishes verified
Onyx behavior from mainnet preparation. The app's Usage page reports indexed
activity, not adoption forecasts, token price guarantees or unique humans.
