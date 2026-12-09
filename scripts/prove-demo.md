# DEMO-only acceptance proof

`prove-demo.py` is fixed to the deployed Onyx DEMO3 path. It has no live realm flag or
live deployment command. It uses `imara-dev` and `imara-attester-1` as two test users;
prices are changed only in DemoFeed, never in Clarion.

Preview a phase without signing:

```sh
python3 scripts/prove-demo.py T01
```

A fresh instance runs T01, T02, T03 and T04 in order with `--execute`. Each transaction's
command, output, hash and block height is saved immediately in `evidence/r6/demo3/`.
The script refuses existing evidence paths. `--attempt <label>` creates a fresh evidence
folder, but never replays confirmed transactions automatically: inspect actual chain state
before selecting another attempt. Only a proven account-query failure before signing can
be retried, at most three times. All uncertain outcomes stop for reconciliation.

T01 includes a second borrow and a real IMD transfer covering the owner's borrowing fees,
then verifies full close and collateral return. T02 keeps that second trove as the liquidation
target; the SP covers full debt including reserve. T03 restores the DEMO price and verifies
redemption value and the SP fee. T04 proves savings share issuance and fee accrual. Its
summary is `T04-savings-demo3.md`, distinct from the PRD's T04 SP-accounting test.

After T04, `stale-start --execute` stamps a fresh price and records the actual height. Wait
until the recorded `first_stale_height` (set height + 901), or run `T05 --execute --wait`.
The wait polls actual height every 40 seconds with a bounded timeout. `T05 --execute` then includes
an intentionally rejected Borrow transaction in a real block, checks that no protocol debt,
collateral or supply changed, verifies Repay still works, and restores the DEMO price.
There is no clock override, fabricated stale state, or fake oracle evidence.

These on-chain proofs have real testnet custody effects. They are one-time acceptance
scripts; the already-deployed instance is not a fresh fixture and should not be replayed.
GNOT in the demo remains testnet funds. IMD in this realm is the DEMO ledger and is separate
from the live v2 token. Live v2 deployment and its real Clarion-priced open are recorded
in evidence/T01-live-v2.md. v1 and demo2 evidence remains historical.
