# R0 final funding report — 2026-12-09

User target: 150 GNOT per attester. Deploy/prove both realms first; retain at least
100 GNOT in imara-dev. This supersedes the earlier 250 GNOT proposal.

All balances were checked before any deployment: imara-dev 460.316400 GNOT after
the confirmed 300 GNOT faucet claim; attesters 214.925900 / 7.938200 / 7.833900 GNOT.
No additional faucet claim was attempted by the agent.

Reviewed demo2 and live v1 are deployed and active. Demo2 T01–T05 passed, including
real 900-block staleness. Live T01 locked 500 GNOT and borrowed 10 IMD at a real
Clarion price (12.05 IMD total debt). See [proofs](M6-demo2.md) and [live proof](T01-live.md).

For live collateral, reclaimed 80 GNOT from the old DEMO trove after setting its
explicitly labelled DemoFeed to $10/GNOT; it retains 10 GNOT collateral and 42.255
IMD debt. No Clarion price was fabricated. Attester 1 transferred 175 GNOT to the
deployer. Both commands were shown before execution. New demo2 retains 90 GNOT
collateral; the live realm retains 500 GNOT. These are collateral, not gas expense.

After all proofs and final real-price submissions, imara-dev had 105.646300 GNOT.
Reserve 100.000000, minus 0.075000 for three native transfer fees, leaves 5.571300
GNOT. Top-ups were 1.284134 / 1.890233 / 2.396933 GNOT. Commands and arithmetic were
shown before broadcasting; actual balances match the plan.

| Account | Final GNOT | Target GNOT | Shortfall GNOT |
|---|---:|---:|---:|
| imara-attester-1 | 9.155834 | 150.000000 | 140.844166 |
| imara-attester-2 | 9.155833 | 150.000000 | 140.844167 |
| imara-attester-3 | 9.155833 | 150.000000 | 140.844167 |
| imara-dev | 100.000000 | 100.000000 reserve | 0.000000 |

**Exact remaining liquid-balance shortfall: 422.532500 GNOT.** This excludes future
funding transaction fees. Funding through imara-dev in three more transfers at the
current 0.025 GNOT fee would require 422.607500 GNOT in total.

Final top-up transaction hashes:
- `6rXJfToDsPb1Xq45dz4bgiZuen6i1ZUnEMQm3BYhrd4=`
- `+mbtkAcSILId+OaAVDyCh8CB3u+PTsMOxoyy/D/jRAE=`
- `f2aM0EZhGTngp4ppYXy4uek7pQKHEccKP/EKNMb7O6Q=`

Raw evidence: `review/deploy/balances-initial.json`, `balances-before-final-funding.json`,
`final-funding-plan.json`, `final-topup-*.json`, `balances-final.json`.

The final real-price bot run posted from all three keys, read back quorum 3 and ok=true
at 0.03776761 USD/GNOT, then deliberately failed loudly for low runway. Warning threshold
is ONE day of budget (30 GNOT); the warning does not block funded submissions. A key
unable to pay its own gas/actual storage is skipped individually, with others continuing.
Price/source/identity/stake validation remains fail closed. See `final-oracle-refresh.log`.

Manual feed only before December 17. Continuous window remains every 30 minutes from
2026-12-17 00:00 UTC to 2026-12-22 00:00 UTC. Five days requires 240 submissions per
key; budget 150 GNOT each using the retained 625,000ugnot per-submission allowance.
Current balances do NOT fund that complete window; the shortfall above is explicit.
