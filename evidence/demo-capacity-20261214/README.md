# Demo signature capacity and dev buffer — December 14, 2026

Read-only health snapshot: **2026-12-14T00:51:31.838443+00:00**. Live and Demo are AVAILABLE; every
feed account is FUNDED. No protocol changes, mainnet transactions or manual
fund transfers were made. The user plans another incoming buffer credit later;
that announced credit is not counted and was not needed to complete this audit.

## Signature counts

| Measure | Count |
|---|---:|
| Original active batch remaining at00:36 UTC | 758 |
| Normal paid-post estimate at final snapshot | 574 |
| Normal estimate plus20% | 689 |
| All remaining Cloudflare + GitHub trigger slots | 1147 |
| Every hosted slot plus20% signature reserve | 1377 |
| Locally prepared replacement batch | 1536 |
| Currently unused signatures in that replacement | **1535** |
| Surplus above all hosted slots plus20% | 158 |

The original batch covered the normal estimate, but not every hosted trigger.
The replacement covers even the upper bound in which every fallback is paid.
Cloudflare runs at07/27/47; GitHub fallback at17/37/57:144 opportunities/day,
counted exactly from the snapshot to the exclusive **2026-12-22 00:00 UTC**
cutoff. Local timers and unscheduled manual dispatches are excluded. Fresh-price
skips normally mean around72 paid Demo calls/day rather than144. Counting is
exclusive of cutoff and precise at subsecond/UTC-offset boundaries.

The key stayed local. The fixed calls remain Onyx-only SetDemoPrice(100000000),
zero native send, gas20M, fee0.025 GNOT and max storage0.01 GNOT each. Preparing
signatures costs no gas and broadcasts nothing. The replacement's maximum
fee/storage authorization if all1536 calls were used is53.76 test GNOT; this is
not claimed spending. Each of the1536 documents was independently signature-
verified locally. See [build log](signature-build.log) and
[current-nonce verification](replacement-current-signature.json).

Replacement slots3–6 were uploaded while slots1–2 remained unchanged, allowing
old jobs to keep their old manifests during rotation. New code and the public
manifest are published together. See [Secret metadata, names/times only](secret-slot-metadata.txt).
No signed batch, mnemonic, password or private key is in the repository.

## Sequences and expiry

- Chain: onyx-1, account number **6699**, current sequence
  **154**. Replacement covers sequences
  **153–1688** inclusive.
- Every included outgoing dev Onyx transaction consumes a slot. The runner
  selects the current sequence, so an unrelated outgoing transaction skips one
  entry instead of invalidating all later entries. Extra activity can eventually
  exhaust capacity; health flags that against the full hosted-slot bound.
- **Incoming GNOT does not advance the recipient's sequence**, so the planned
  buffer credit does not invalidate or consume these signatures. Mainnet state
  is separate; no mainnet transaction was performed.
- These normal-account signatures have **no native time/block expiry**. The
  exclusive December22 stop is enforced by the workflow and before prepare/
  broadcast. Demo's900-block price freshness starts when a call executes,
  rather than when its signature was created.
- The latest intent artifact checked here expires **December28**, after cutoff:
  [actual GitHub expiry metadata](intent-artifact-expiry.json). Queue Secrets
  persist until changed/deleted. The existing hosted nonce guard still refuses
  a repeat of an uncertain current-nonce broadcast; read-only reconciliation is
  required in that case. A chain/account-identity change also requires rebuilding.

The existing Cloudflare trigger PAT was confirmed by the owner to expire next
year, as recorded in [the trigger notes](../../scripts/cloudflare/README.md).
Its value was not read or changed. GitHub's per-job runtime tokens are renewed
for subsequent jobs; their lifetime is not a signature expiry.

The signing SDK is pinned Gno v1.8.1 commit296f29ac3a70e2110bdc84c0975aa43625b31132.
Its [Tx fields](https://github.com/gnolang/gno/blob/296f29ac3a70e2110bdc84c0975aa43625b31132/tm2/pkg/std/tx.go)
have no timeout; [the ante handler](https://github.com/gnolang/gno/blob/296f29ac3a70e2110bdc84c0975aa43625b31132/tm2/pkg/sdk/auth/ante.go)
advances signer sequences. Demo's execution height assignment is in
[oracle.gno](../../gno/r/imara/demo/oracle.gno). Earlier hosted receipts also
show signatures created hours earlier executing at fresh later block heights.

## Dev buffer and which account to fund

Actual dev-wallet balance: **60.425254 GNOT** at the snapshot,
address `g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh`. Demo forecast plus20% protects
**17.220000 GNOT**; the existing operating reserve adds
**20.000000 GNOT**. Available for Live top-ups before
native transfer fees: **23.205254 GNOT**.

**No Live top-up is needed now.** Watch **imara-attester-2** first: it has
the smallest headroom, **1.519500 GNOT**, above its
remaining-cost-plus20% target. This is watch priority, not a request to transfer
money before it needs funding.

If an account goes low, health names its exact address and shortfall, prioritizes
projected exhaustion ahead of a missing reserve, rounds a suggested top-up up
to whole GNOT, includes0.025 GNOT gas and checks the available source buffer.
It prints a **review-only** topup.py command without --submit. It never signs
or transfers, and fails closed on stale cost data or unknown balances. The next
health run automatically sees a later incoming credit after it actually lands.

```sh
python3 scripts/attester/health.py
python3 scripts/attester/health.py --json
```

[Readable final output](health-final.txt), [full snapshot](health-final.json),
and [before snapshot](health-before.json). Existing cost measurements remain
in [the receipt-based profile](../../scripts/attester/cost_profile.json).

## Validation

**168 operational Python tests passed**, including full-hosted-slot counting,
subsecond/cutoff bounds, large bounded batches, unused-slot rotation, insufficient
signature capacity, failed/stale balances, transfer-fee reserves, future-credit
exclusion and the CLI's explicit buffer/watch output. **405 Gno tests passed**
before commit. Python byte compilation and Go presigner vet passed. No protocol
source or mainnet runbook changed. Both hosted feeds remained active throughout;
local timers remain stopped. The initial incomplete test fixture failure is
retained beside the passing logs. Prior web/Worker validation is in
[the hosted handover report](../hosted-feeds-20261213/README.md).
