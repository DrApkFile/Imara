# Signer rehearsal on the local v1.9.0 node (2026-12-16)

**Local-node numbers, not on-chain receipts.** `rehearse.py` runs the real
`scripts/attester/mainnet_post.py` and the real v1.9.0 `gnokey` against the
local node from `../README.md`, with the planner pointed at the local packages
and the rehearsal keys `rh-att1..3`. Two things are swapped for the rehearsal:
the price is a local test input, not a quote, and the key restore copies the
rehearsal keybase because the rehearsal keys have no saved mnemonic. The
restore's address check was run separately against a v1.9.0 `gnokey add
-recover` with a freshly generated 24-word mnemonic, and its output has the
`<name> (local) - addr: <address> ` form the signer checks.

| Run | Price input | Result |
|---|---|---|
| `run-1-market-move.jsonl` | 0.044 USD, 2.3% above the samples | all three due (`market_move`); three simulated-first posts landed, about 2,164,000 gas each |
| `run-2-same-price.jsonl` | same price, one block later | all three skipped (`fresh_unchanged`); no key restored, no transaction |

`balances.txt`: each post took exactly **3,750 ugnot** (the gas fee) and no
storage deposit, so a signer funded with 1.5 GNOT covers 400 posts. At one
heartbeat post every 450 blocks (about 29 minutes) that is about 0.18 GNOT a
day per signer, or about 0.9 GNOT each from 17 to 22 December. The signer
stops posting when a balance is below 13,750 ugnot (fee plus storage cap), so
the attesters can never spend more than the 4.5 GNOT sent to them.
