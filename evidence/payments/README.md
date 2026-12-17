# IMD payments kit — mainnet and Onyx evidence

Built and tested independently of Imara's protocol. **Both new packages are
live on Onyx** (read with `vm/qpkgmeta_json` on 2026-12-16 at 23:08 UTC: status
`live` for each, same creator, heights 1824971 and 1825114). The tip jar page
renders and records 0 IMD of payments so far.

## Mainnet (gnoland-1)

Both packages were deployed to mainnet on 2026-12-17 from the same key, at the
same paths, after a cost rehearsal on a local v1.9.0 node
([rehearsal](../local-rehearsal-v1.9.0/payments-kit/README.md)). Each submit is
in the [launch sheet](../../briefing/MAINNET_LAUNCH.md), steps 11 and 12.

| Package | Height | Transaction hash | Gas used | Live |
|---|---|---|---|---|
| `payments/v1` | 2344845 | `rPx/oW9S9wHO7+NFg7M9B8jchpB2DuHdEBCs0ug1Bno=` | 20,144,155 | 10:19 UTC, storage 0.8213 GNOT |
| `tipjar/v1` | 2347200 | `fL8B9Tp8DFLTpyfc4q6ISzKQmLd8aZQyIqG2ZcD/Hvk=` | 23,897,780 | 12:51 UTC, storage about 2.1657 GNOT |

Read on 2026-12-17 at 12:53 UTC: the tip jar renders on gno.land with owner
`g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh` and 0 IMD of payments, and imara-dev
holds 74.0474 GNOT. Its page still opens with "Onyx testnet only", because that
line is in the realm's code and a published path can't be changed. Mainnet has
no IMD until its first trove opens, so the mainnet tip jar has no payments yet. The Onyx record below is unchanged.

## New paths

- Library: `gno.land/p/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/payments/v1`
- Example: `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/tipjar/v1`

[Builder README](../../gno/p/imara/payments/README.md) and
[example source](../../gno/r/imara/tipjar). Requests carry a micro-IMD amount,
memo, exclusive expiry block and fixed payee. The pure kit derives the payer
from the consuming realm's verified immediate caller, checks the exact existing
Live IMD identity, then spends that realm's explicit GRC20 allowance directly
to the payee. It holds no funds and does not read an oracle. The example stores
one-time paid/cancelled status and receipts in a private AVL map, with escaped,
bounded gnoweb approval/checkout links. No ledger, teller, callback or mutable
store is exposed. No existing protocol/math/oracle package was edited.

## Confirmed source submissions

| Item | Transaction hash | Block | UTC publication time | Gas used | Fee paid | Storage at submission | Deferred storage cap |
|---|---|---:|---|---:|---:|---:|---:|
| payments/v1 | `JElbVt/2hRX38laZAX5bHEi/aM+7VE2ddA2e3y3ctQM=` | 1824971 | 2026-12-13 07:04:52 UTC | 20,144,093 | 0.075 GNOT | 0 | 5 GNOT |
| tipjar/v1 | `FDnHb8xe1uB48teziFxUyW6xJWn7cXLbpzIJE9iEDeg=` | 1825114 | 2026-12-13 07:13:22 UTC | 23,897,718 | 0.075 GNOT | 0 | 5 GNOT |

Both commands used gas limit 60,000,000, no native send, chain `onyx-1`, local
`imara-dev`, and unused paths. **Total fees paid: 0.15 GNOT.** Under the inert
policy, storage charging/init is deferred until approval; the combined declared
storage ceiling is 10 GNOT, not a claim that 10 GNOT has been spent. Storage
charged at activation is not recorded here. The protected 100 native test
GNOT reserve remained covered, including these caps.

`verified-submissions.json` independently checks each hash from actual block
transaction bytes, creator, exact new package path, no send, gas fee/limit,
maximum deposit, all submitted source bytes (local test replace removed), and
successful deliver result. Raw blocks/results and expanded commands are retained.
No fixture token or local result is described as a real IMD payment.

## Timed-out broadcast reconciliation

The example CLI reported a timeout from `broadcast_tx_commit`. Initial
read-only checks showed the path absent, balance unchanged, account sequence 136,
and an empty synced-node mempool. The intent stayed pending; no new transaction
was broadcast. During preparation of a fixed-sequence recovery, a fresh
read-only guard detected sequence 137 and the now-submitted example at 1825114,
so it stopped **before creating/signing any transaction document**. The original
submission was then recovered and verified from the block. The read-only hash
probe's missing-document error is retained; it did not sign or broadcast.

See `deploy-example.json` (CLI timeout), `deploy-example-reconciled.json`
(successful original inclusion), `recovery-guard-state.json` and
`recovery-preparation-aborted.json`. There was **one original example broadcast,
zero retries/recovery broadcasts, and no duplicate fee**. No unresolved signing
intent remains. The submit wrapper refuses repeats, unresolved intents, wrong
paths, insufficient reserve and CI key access.

## Activation history

Both packages were later enabled and read `live` on 2026-12-16 (see the top of
this page). The record below is how they stood before that.

At the final recorded check (`status-final.json`, height 1825188), both packages
were `inert`, `pending:true`, reason **waiting for a package approver to enable
it**, each with its original creator, height and 5 GNOT maximum deposit.

[Onyx GPAS](https://gpas.onyx.testnets.gno.land/) reports **degraded**, last checker
pass **2026-12-12 05:11:28 UTC**. Both exact-path lookups return HTTP 404, `No
package ... is known`. This is **no checker verdict**, not an observed lint,
compile or policy rejection. Raw HTML is retained in `gpas-index.json`,
`gpas-kit.json` and `gpas-example.json`. A short operator message is drafted in
[GPAS_MESSAGE.md](GPAS_MESSAGE.md); it was not posted.

Check status without keys or transactions:

```sh
python3 scripts/payments/status.py
```

Now that both packages report live, the prepared follow-up can be reviewed:

```sh
python3 scripts/payments/status.py --prepare-proof
python3 scripts/payments/onyx.py request
python3 scripts/payments/onyx.py approve
python3 scripts/payments/onyx.py checkout
```

These commands only prepare/print a proposed 0.1 IMD payment plan. Actual writes
require explicit `--submit`; each command and amount must be shown first. The
future proof sends 0.1 existing Live IMD from imara-dev to a separate locally
controlled Onyx rehearsal account. It has **not been run**, and no payment hash or
balance change is claimed. Every proof write requires both dependencies active;
approval/checkout also verify stored request amount, payee, expiry, memo and
merchant against the reviewed plan.

## Validation

- **405 passing Gno tests**: the existing 379 plus **26 new** (14 kit, 12 example).
  `final-full-tests.log`, exit 0 in `final-tests-exit.json`.
- Seeded 128-step sequence checks balances, total supply, direct delivery,
  receipt/request equality, expiry and no duplicate accounting after every step.
- Other cases: counterfeit/nil/wrong-decimal tokens, zero/oversized amounts,
  malformed/bounded memos, native send refusal, exact/exceeded allowances,
  balance failure atomicity, stale/foreign realm context, proxy impersonation,
  legitimate realm payer, unauthorized request/cancel, double checkout, cancelled
  and expired requests, missing IDs, overflow and bounded/escaped render links.
- **8 passing Python operation/status tests** in `script-tests-final.log`.
- Gno formatting and full-repository lint passed; `lint-all-final.log` is clean.
- `source-digests.json`, exact block source comparison and secret scan retained.
- Existing protocol packages and mainnet paths/runbook remain unchanged. No web
  or contract-version redeploy, wallet popup, GNOT collateral transfer, mint or
  oracle post was part of this task. No mainnet transaction was attempted.
