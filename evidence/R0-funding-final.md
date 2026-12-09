# R0 final funding — R6

Updated 2026-12-09. Final verified balances after deployment, proofs, transfers and manual price refresh.

The prior 150-GNOT/key report is preserved in [historical funding](r6/funding-before-R6.md).

Continuous window: **2026-12-17 12:00 UTC to 2026-12-22 00:00 UTC**,
every 30 minutes, half-open interval; manual otherwise. This is 108 hours and
**216 submissions per attester**. At 25,000ugnot gas + 600,000ugnot storage
allowance, budget **135 GNOT per key, 405 GNOT total**. Manual runs and future
funding fees are additional. The user will top up daily before December 17;
unreceived future faucet claims have not been counted.

Priority: v2 + demo3 deploys, fresh real-price small live v2 trove, demo3
T01–T05, then attesters; retain **at least 20 GNOT in imara-dev**.

Balances were checked before broadcasting: dev 100 GNOT; attesters
309.155834 / 9.155833 / 9.155833 GNOT. The 300 GNOT top-up was confirmed.
The displayed 200 GNOT attester-1 → dev transfer cost 0.025 GNOT and is verified
at height 1733319. Both realms are active. Live v2 locked 133.633646 GNOT at
200% ICR for a 2 IMD borrow. Demo3 retains 90 GNOT after its proofs. v1 and
its 500 GNOT collateral remain untouched. Collateral and Clarion stake are
excluded from liquid gas balances.

| Account | Verified GNOT | Target GNOT | Shortfall GNOT |
|---|---:|---:|---:|
| imara-dev | 20.000000 | 20.000000 | 0.000000 |
| imara-attester-1 | 43.562418 | 135.000000 | 91.437582 |
| imara-attester-2 | 43.562418 | 135.000000 | 91.437582 |
| imara-attester-3 | 43.360918 | 135.000000 | 91.639082 |

**Exact remaining attester shortfall: 274.514246 GNOT.**
This excludes future native funding transfer fees and manual price submissions.

Snapshot: [balances-final.json](r6/balances-final.json), read at 2026-12-09T12:29:52.425755+00:00.
The retained 0.625 GNOT/call allowance is conservative. The manual run before
live open measured 0.3363 / 0.3363 / 0.5378 GNOT per submission, including actual
storage deposits; no future cost decrease or storage refund is assumed.

The bot posts funded keys and verifies fresh quorum before a loud failure below
one day of estimated runway (30 GNOT). The first R6 manual run did this correctly
for keys 2/3. Exact source timestamps, medians, hashes, fees and storage deposits:
[manual oracle log](r6/manual-oracle-before-open.log).

All final funding commands were displayed before broadcasting; each transfer and
the hosted manual refresh are preserved in `evidence/r6/`. Funding targets cover
the scheduled window only. Keep topping up to cover remaining manual runs as well.

## Final funding transfers

| From → to | GNOT | Height | Transaction |
|---|---:|---:|---|
| imara-attester-1 → imara-attester-2 | 33.513016 | 1734553 | `zd2oCBBc7RBbltmF9my8d1Jf6LRVR6D8s+rhI3KFjn0=` |
| imara-dev → imara-attester-2 | 1.566169 | 1734556 | `yBzwAvsyAOUSEWAI6Ff5Kwn+L4T6P9PY8ptYIuFeDww=` |
| imara-dev → imara-attester-3 | 35.280685 | 1734559 | `Jd8Q83GMgSMOwVTsMjRIXxgUb83bgP+CKT2KboB83VE=` |

Three 0.025 GNOT transfer fees (0.075 total) were included in the displayed plan.
All three attesters had 43.898718 GNOT after equalization. The subsequent hosted
manual run cost 0.3363 / 0.3363 / 0.5378 GNOT, explaining the final balances.
[Hosted run 48301836714](https://github.com/DrApkFile/Imara/actions/runs/48301836714)
succeeded, including temporary-key cleanup; the [on-chain readback](r6/hosted-refresh-readback.json)
reports quorum 3 and `ok=true` at 0.03754476 USD/GNOT. Exact public quote timestamps
and submission hashes are retained in [the hosted log](r6/hosted-refresh.log).
