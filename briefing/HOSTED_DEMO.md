# Hosted Demo3 refresh, without a hosted deployer key

Demo3 accepts SetDemoPrice only from imara-dev. The deployed protocol and that
authorization remain unchanged. imara-dev is also the mainnet deployer and its
private key, mnemonic, password and encrypted key export must stay local.

The hosted solution uses a finite batch of **pre-signed Onyx transactions**.
Every document is exactly SetDemoPrice(100000000), zero native send, gas20M,
fee0.025 GNOT and maximum storage0.01 GNOT. The local batch signer decrypts the
key once in process memory, signs only this hardcoded call for onyx-1, checks
every signature, and writes only signed transactions to a private directory
outside the repo. A separate verifier checks every document's signature against
its exact chain/account/sequence. No transaction is broadcast during preparation.

The compressed signed calls use GitHub Secrets IMARA_DEMO_QUEUE_1 through at
most8. The manifest's chunk_start selects the first slot (default1 for older
batches). December14's replacement uses slots3–6; slots1–2 remain unchanged for
old in-flight jobs. The committed manifest contains only count, account number,
sequence range, cutoff and a SHA256 integrity digest. **These are bounded
transaction authorizations, not wallet keys**: hosted runners cannot change the
amount, send coins, call another function, or sign on mainnet. December14's
replacement1536 signatures have aggregate maximum fee/storage authorization
of53.76 test
GNOT if every one were used; this is not claimed spending. Only actual included
receipts establish spending. The deployed feed has measured0.025 GNOT/post.

The existing dedicated Cloudflare Worker dispatches attester.yml every20 minutes
at07/27/47. Its new independent Demo job runs alongside the market-attester job;
a Live market-provider/funding failure does not suppress Demo. GitHub's
17/37/57 schedule is the hosted fallback. All runs share workflow concurrency.
No attester keys or Demo signing material are stored in Cloudflare.

The Demo job skips when the stored$1 price is available and younger than300
blocks, so the10-minute fallback normally costs nothing while a20-minute primary
run refreshes the feed. This leaves more freshness margin for a late run than
copying Live's450-block threshold. Demo remains budgeted at72 posts/day. It:

1. Verifies current synced, recent Onyx headers, price and dev auth state.
2. Reads the most recent durable hosted intent from GitHub artifacts. If its
   nonce is still current, refuses a repeat. If auth state has consumed that
   nonce, the old signature cannot land again; this alone does not claim that
   the old call succeeded.
3. Selects the pre-signed document for the **current nonce**, verifies its fixed
   payload and signature/hash, and uploads a public intent artifact successfully
   **before** one broadcast. API/history/upload failures prevent broadcasting.
4. Rechecks nonce and cutoff, attempts exactly one broadcast and verifies fresh
   price readback. A timeout preserves the known hash and guard; no automatic
   uncertain retry. Result artifacts retain confirmed or uncertain outcomes.
5. Deletes the private signed document from the ephemeral runner.

An unrelated dev Onyx transaction consumes one nonce slot, rather than
invalidating the rest of the batch. Receiving GNOT does not consume a nonce.
The capacity check in health.py reports the normal paid-post forecast separately
and warns when signatures cannot cover every remaining hosted trigger slot plus
20%, including fallback slots that normally skip. Local timers are excluded. Large
unexpected Onyx activity can require replenishing the batch locally. Mainnet
nonces and signatures are separate. Hosted jobs never sign anything.

The exclusive stop is **2026-12-26 00:00 UTC** (moved from December 22 on 2026-12-18; the signed calls carry no date, so only the manifest's cutoff changed), checked by the workflow and both
prepare/broadcast phases. Signatures themselves have no cryptographic expiry;
the hosted guards enforce timing. Treat the queued authorizations as sensitive
and do not publish them or upload them as artifacts. Artifacts contain only
public intent/result metadata, never signed-document batches.

To disable new hosted Demo jobs:

```sh
gh variable set IMARA_HOSTED_DEMO_ENABLED --body false --repo DrApkFile/Imara
# Inspect/cancel an already running job separately; reconcile its known hash.
gh run list --workflow attester.yml --repo DrApkFile/Imara
```

The local Demo and Live-dispatch timers are stopped and disabled for the hosted
handover proof. They are a deliberate operator recovery option; do not enable
them while diagnosing an unresolved intent. Public health:

```sh
python3 scripts/attester/health.py
python3 scripts/attester/health.py --json
```

Replenishing a batch requires local imara-dev signing, printed fixed-call caps,
current account/intent reconciliation, verified tooling, private backups,
uploading the replacement signed-call Secrets and publishing its manifest.
Choose unused contiguous Secret slots via --chunk-start so old jobs keep their
own manifest and Secrets until the replacement code/manifest is published.
Overlapping nonce ranges are counted once, using only the active manifest.
The builder refuses CI and repository-contained backup directories. All
mainnet transaction approvals remain separate; none is authorized by this setup.

health.py also prints the actual dev-wallet balance, protects the Demo funding
forecast plus20% and a20 GNOT operating reserve, and names which Live attester
needs funding first. At-risk accounts rank ahead of accounts missing only their
reserve. With no shortfall it names the smallest reserve margin to watch. Review
commands do not submit transactions. Announced future GNOT is never counted.
Current audit and exact counts: [December14 report](../evidence/demo-capacity-20261214/README.md).
