# MN1 — mainnet deployment runbook (approval required)

**No mainnet transaction is authorized or broadcast by this runbook.** Every
future broadcast must be shown with its exact command, fee, gas wanted and
maximum storage deposit; wait for the user's explicit yes for that transaction.
imara-dev stays local and never enters GitHub or Cloudflare. Mainnet GNOT is real.

## Update 2026-12-16: use `MAINNET_LAUNCH.md` for the commands

- Mainnet GNOT arrived: imara-dev holds 100 GNOT (Gnome Tavern gas grant,
  block 2,323,574). Nothing is deployed yet; all three paths read `absent`.
- Mainnet now runs gno.land **v1.9.0**, not v1.8.1. The deploy and posts were
  rehearsed again on a local v1.9.0 node (`evidence/local-rehearsal-v1.9.0/`):
  costs are unchanged, and the commands now use caps sized from it.
- **`briefing/MAINNET_LAUNCH.md` is the command list to run.** Its fees, gas
  limits and storage caps replace the ones in "Proposed mainnet broadcasts"
  and "Attester funding" below, which are kept as the earlier record.
- The Onyx rehearsal oracle never activated; the local v1.9.0 rehearsal
  takes its place, so "Complete the Onyx rehearsal first" no longer blocks.
- Order: mathx and oracle back-to-back, then the protocol **only after both
  are live** (submitting it earlier is accepted, but enabling it fails until
  its imports are live).
- The three mainnet attester mnemonics are stored as repository secrets and
  read only by the off-by-default `sign` job (see `MAINNET_AUTOMATION.md`); the
  line below saying nothing is added to GitHub Secrets is out of date. imara-dev still never leaves Kenephil's machine.

## Current checkpoint (2026-12-12)

The minimal oracle and mainnet protocol variant are built locally. The full
Gno run passed 379 tests (including generated rehearsal copies), web lint/build
passed and 193 web tests passed. Three preparation safety tests passed. See
`evidence/mn1/` and `evidence/gpas/` for exact validation records.

The Onyx oracle submission succeeded at height1805481, gas used13,547,043:
`n5E3E/kLish/tj2vb5F+vxYYWIRDakLDXYrQu+Lh++Y=`. Submission is not activation.
At20:36 UTC its metadata was still `inert`, `pending:true`, reason
`waiting for a package approver to enable it`. `vm/qinertpaths` lists the exact
path. Onyx GPAS reports degraded, last checker pass2026-12-12 05:11:28 UTC;
the exact-path lookup returns404, `No package ... is known`. This is an unknown
checker verdict and a stalled approval, **not an observed code rejection**.
Mainnet GPAS independently reports automatic, last pass20:35:58 UTC; current
mainnet `code_submission_policy` is also inert. Its healthier checker does not
guarantee a particular activation time. First-record storage, subsequent overwrite
cost, protocol deployment and protocol action receipts remain **—** until the
approver enables the oracle and the ordered rehearsal completes. No substitute
local result is described as an on-chain rehearsal.

### Local-node rehearsal, 2026-12-12 (local numbers, not on-chain)

While Onyx stays stuck, the full order (mathx, oracle, protocol, then open,
AddColl, Stability Pool, savings deposit and withdraw, redeem, liquidation)
was run on a local v1.8.1 node with mainnet's vm/auth params and the inert
policy, using throwaway local keys. Evidence and every command:
`evidence/local-rehearsal/`. Measured deploy cost to imara-dev: **0.300 GNOT
fees + 15.1515 GNOT storage = 15.4515 GNOT**. Two plan fixes came out of it and
are applied below: the protocol must be uploaded from a staged copy without
the `[[replace]]` line (the chain refuses it otherwise), and protocol calls
need a 2 GNOT storage cap (OpenTrove stores 1.0165 GNOT). Under the inert
policy the storage deposit is taken from imara-dev **when the approver
enables** each package, so imara-dev must still hold it then.

## Fixed identities and paths

Required deployer: `imara-dev`,
`g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh`.

| Key (new, mainnet only) | Address |
|---|---|
| imara-mainnet-attester-1 | g1nvjgkpzak2kuc732zehp9zs9jczc288q9lprur |
| imara-mainnet-attester-2 | g1wtew5qxgqzt99qspldctzlk4y8mkmzv9dla677 |
| imara-mainnet-attester-3 | g16zdeexk6qhtc5vp9vuwh5sjyx6nlw8l7ckgal5 |

Each mnemonic backup was recovered into a temporary isolated keybase and its
address checked. Keybase/backups live under `~/.config/imara-mainnet/` with
private directory/file permissions. Never cat those files or add them to Git.
Separate throwaway keys under `~/.config/imara-rehearsal/` serve Onyx only.

Permanent mainnet paths, in order:

1. `gno.land/p/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/mathx/v1`
2. `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/oracle/v1`
3. `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2`

RPC `https://rpc.gno.land:443`; chain ID `gnoland-1`; gnoweb `https://gno.land`.
Never repoint the Onyx attester workflow to mainnet. Its keys are different.

## Build and review (no transactions)

From the repository root:

```sh
python3 scripts/mainnet/build.py
python3 scripts/mainnet/build-rehearsal.py
GNOROOT="$HOME/.gno/src" GOMEMLIMIT=1GiB "$HOME/.gno/bin/gno" test -v ./gno/...
python3 -m unittest discover -s scripts/mainnet -p 'test_*.py'
python3 scripts/mainnet/scan-private.py
npm --prefix web run lint
npm --prefix web run build
npm --prefix web test
```

The generator changes only the oracle import/source labels, quorum 3→2, mainnet
Render disclosure/quorum text, corresponding test expectations, local module
replacement, and adds a real two-signer adapter integration test. All other v2
files must match byte-for-byte. It never rewrites Onyx v2. The oracle stores
exactly 3 fixed records, overwrites the caller's record, enforces user-call auth
and zero attached coins, and exposes scalar copies only. Median: middle of 3,
floor mean of 2, unavailable below quorum or after 900 blocks.

Do not run a new build over a package directory after reviewing its digest.
Record file digests, Gno version and commit before seeking deployment approval.
Check actual mainnet dependency source versions again before the final build;
existence alone is not a compatibility or approval guarantee.

## Complete the Onyx rehearsal first

Read `evidence/mn1/REHEARSAL_PLAN.md` and the current receipts/journals. Never
repeat a confirmed step or retry a pending unknown broadcast. Preserve failures.
The local runner refuses repeats and enforces imara-dev's100 GNOT liquid reserve.
The first1M-gas funding attempt failed in simulation, height0 with empty hash;
its intent is archived separately. Corrected2M-gas funding transfers succeeded.

After the oracle metadata reports **live**, continue in this exact order:

```sh
python3 scripts/mainnet/oracle-plan.py rehearsal --submit-rehearsal
python3 scripts/mainnet/rehearse.py deploy-protocol
# Wait for the protocol's metadata to report live; never treat addpkg as activation.
python3 scripts/mainnet/rehearse.py open
python3 scripts/mainnet/rehearse.py sp
python3 scripts/mainnet/rehearse.py savings
python3 scripts/mainnet/rehearse.py withdraw
python3 scripts/mainnet/rehearse.py redeem
```

Every funding/call command and amount must be shown before its step. The plan
locks100 GNOT and borrows2 IMD only with a fresh price validating150% MCR,
deposits0.5 IMD to each vault, withdraws all received sIMD shares, and redeems
0.01 IMD, leaving2 IMD net debt. Each planned protocol call requests30M gas,
0.0375 GNOT fee and 2 GNOT maximum storage (raised from 1 GNOT: the local
v1.8.1 rehearsal measured OpenTrove at 10,165 bytes, 1.0165 GNOT). If simulation needs more, show revised
caps first; do not silently raise them. Refresh only with newly fetched market
quorum if the900-block window expires while waiting for activation.

To measure overwrite costs using freshly fetched real quotes (testnet only):

```sh
python3 scripts/mainnet/oracle-plan.py rehearsal --submit-rehearsal --force-rehearsal-overwrite
```

This overwrite option is explicitly refused for mainnet. Query `vm/qstorage`
before first posts and after the repeated round; record gas, storage delta,
fees, final bank balances and protocol custody/supply. Update the budget with
actual receipts and activation charges. Do not label missing values zero.

## Mainnet preflight (read-only)

```sh
gnokey query bank/balances/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh -remote https://rpc.gno.land:443
gnokey query auth/accounts/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh -remote https://rpc.gno.land:443
gnokey query params/bank:p:restricted_denoms -remote https://rpc.gno.land:443
gnokey query params/vm:p:code_submission_policy -remote https://rpc.gno.land:443
gnokey query params/vm:p:storage_price -remote https://rpc.gno.land:443
```

Also check RPC `/status` network=gnoland-1, catching_up=false, fresh block time;
all six external dependencies in MAINNET.md; and exact package metadata for all
three proposed paths. Absent permits a new immutable path; inert means inspect
the exact-path GPAS status and wait/escalate rather than resubmit unchanged code;
live means verify existing code instead of trying to overwrite it. Recheck
spendable balance, native transfer restrictions and fee requirements. Stop if
any differs from the reviewed plan. Check the mainnet GPAS mode again immediately
before deployment: the automatic mode observed on December12 may change.

### Submit early and overlap independent approval waits

Funding arrival alone does not authorize a broadcast. Prepare the exact reviewed
mathx and oracle commands below now; once mainnet GNOT is available, show current
balance, gas, fee and maximum deposit and obtain a separate explicit yes for each.
Submit **mathx, then oracle back-to-back**, without waiting for mathx activation:
the oracle imports no mathx and the packages are independent. Serialize the
deployer's transactions and confirm each submission before the next; no parallel
signing, no repeat of a confirmed addpkg, and no retry of an unknown broadcast.

Poll both exact package metadata paths every60 seconds, using bounded read
timeouts/backoff. Save inclusion height/time and the last inert/first live
observations. As soon as both are live, verify their code/exports and submit the
protocol after its own exact-command approval. Initial oracle funding/posts may
follow while protocol approval is pending; a live oracle with zero samples is
sufficient for the import, but funded price-dependent protocol operations must
wait for real fresh market quorum. There is no deployment dependency on a
first oracle price, and protocol submission need not wait for price funding.

Aim to have all three mainnet paths active by **December17 01:00 UTC**, leaving
24 hours before the hard December18 01:00 UTC deadline. This is a planning
margin, not a measured GPAS SLA. Escalate immediately if GPAS is degraded or
shows a rejection; escalate an otherwise pending package after2 hours. Do not
use that threshold as a reason to delay the initial independent submissions.
The user can post [this Discord draft](GPAS_DISCORD_DRAFT.md); no message has
been sent by the agent.

### Observed package approval timing

| Package / network | Submission | Activation | Observed elapsed / interpretation |
|---|---|---|---|
| Reused mathx v1 / Onyx | December8 08:34:21.361880878Z; block1708302; original addpkg completed08:34:25 UTC | First successful live read completed08:36:26 UTC | GPAS verdict passed08:34:26 UTC (+4.638s); active by+124.724s; exact activation not sampled; reused dependency, not a new rehearsal measurement |
| Rehearsal oracle v1 / Onyx | December12 11:51:53.946289010 UTC; block1805481 | —; still inert at20:36:24 UTC | At least8h44m30s pending; no GPAS rejection visible |
| Rehearsal protocol v1 / Onyx | —; absent at20:38 UTC | — | Not submitted; waiting for oracle activation |
| Mainnet mathx, oracle, protocol | —; all absent at20:38 UTC | — | No mainnet transactions authorized or sent |

The oracle inclusion timestamp comes from its block header, not local command
start time. Metadata `height` is **submission height**, not activation height.
For each future activation, query the activation transaction/block when available;
otherwise report a last-inert/first-live observation interval, never invent an
exact timestamp from polling. Append every package's measured timing here.
Raw RPC responses, GPAS HTML, timestamps and retained read failures are in
`evidence/gpas/`. Original mathx proof is in `evidence/spikes/L2-mathx-*.json`.

## Proposed mainnet broadcasts — SHOW AND WAIT FOR YES, ONE AT A TIME

**Superseded on 2026-12-16 by `MAINNET_LAUNCH.md`** (tighter rehearsed caps).

These are exact proposed commands, **not executed**. Fees/gas limits come from
Onyx evidence; the first reviewed mainnet simulation/admission may require a
revised proposal. Storage limits are ceilings rather than expected charges.

Local v1.8.1 measurements for these three commands (gas used / storage taken
at activation): mathx 11,380,901 / 1.2831 GNOT, oracle 15,644,906 / 1.1504
GNOT, protocol 128,958,916 / 12.718 GNOT. Each fits its gas and storage cap.

Mathx:20M gas,0.025 GNOT offered fee,2 GNOT maximum storage, maximum2.025 total:

```sh
gnokey maketx addpkg -pkgpath gno.land/p/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/mathx/v1 -pkgdir ./gno/p/imara/mathx -gas-fee 25000ugnot -gas-wanted 20000000 -max-deposit 2000000ugnot -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast imara-dev
```

Confirm mathx submission, then propose/approve and submit oracle immediately;
do not wait for mathx activation. Oracle:20M gas,0.025 GNOT fee,2 GNOT storage,
maximum2.025 total:

```sh
gnokey maketx addpkg -pkgpath gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/oracle/v1 -pkgdir ./gno/r/imara/oracle -gas-fee 25000ugnot -gas-wanted 20000000 -max-deposit 2000000ugnot -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast imara-dev
```

Wait for **both** packages to activate. Verify mathx `MulDiv` using known integer
vectors and storage. Verify oracle fixed addresses against committed config, GetPrice
initially unavailable with 0 samples and no exposed setter. GetAttestation must
return scalar zero/unset records. Submit the protocol next; signer funding and
market posts need not hold up that submission. Fund new signers only after
separate approval, then post market quorum with separate exact-command approval
per post. Verify2-of-3 and3-of-3 actual results before price-dependent protocol
actions. Never copy a rehearsed or hand-entered price.

Protocol:200M gas,0.25 GNOT fee,20 GNOT storage, maximum20.25 total.
`gno/r/imara/mainnet/gnomod.toml` keeps a `[[replace]]` for local tests, and
the chain refuses any package that has one ("development packages are not
allowed", seen on the local v1.8.1 node). Stage a copy without it first and
upload the staged copy; only gnomod.toml differs, and the script prints the
digests to record:

```sh
python3 scripts/mainnet/stage-deploy.py ./gno/r/imara/mainnet ./build/deploy/mainnet
gnokey maketx addpkg -pkgpath gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2 -pkgdir ./build/deploy/mainnet -gas-fee 250000ugnot -gas-wanted 200000000 -max-deposit 20000000ugnot -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast imara-dev
```

After activation verify parameters/quorum 2, OraclePrice source, registry key,
zero initial supply/debt/custody, no Demo admin action, and all Render pages.
Record both submission and activation heights/charges, with network-qualified
hashes. No mainnet OpenTrove or other funded protocol action is authorized here.

## Attester funding and bot setup (future approval)

**Superseded on 2026-12-16 by `MAINNET_LAUNCH.md` steps 4 to 8** (1.5 GNOT each, 1,500,000-gas sends, 3,000,000-gas posts).

Propose **1 GNOT per new signer**,3 GNOT total, from imara-dev only after it is
funded for the full deployment budget. Each future MsgSend requests2M gas with
0.0025 GNOT fee, no storage-deposit parameter. Show the full destination-specific
command before asking yes, as in this exact first-key proposal:

```sh
gnokey maketx send -to g1nvjgkpzak2kuc732zehp9zs9jczc288q9lprur -send 1000000ugnot -gas-wanted 2000000 -gas-fee 2500ugnot -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast imara-dev
gnokey maketx send -to g1wtew5qxgqzt99qspldctzlk4y8mkmzv9dla677 -send 1000000ugnot -gas-wanted 2000000 -gas-fee 2500ugnot -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast imara-dev
gnokey maketx send -to g16zdeexk6qhtc5vp9vuwh5sjyx6nlw8l7ckgal5 -send 1000000ugnot -gas-wanted 2000000 -gas-fee 2500ugnot -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast imara-dev
```

Each command above requires its own explicit yes after review. Its maximum
native cost is 1.0025 GNOT: 1 GNOT sent plus the offered 0.0025 GNOT fee.
One GNOT is a startup allowance, not a judging-period runway guarantee. Recompute
coverage from measured first-post/overwrite costs, actual mainnet block cadence,
market deviation and intended operating window before further funding.

```sh
python3 scripts/mainnet/oracle-plan.py mainnet
```

This command is read-only, pinned to gnoland-1 and the new oracle, verifies the
chain and each signer's own sample, fetches current CoinGecko/CoinMarketCap/
Kraken quotes, excludes stale/down/outlier providers, requires at least2 fresh
providers within 3% of the median and floors to 8 decimals. It prints proposed
commands only when age≥450 blocks or price movement≥0.5%; all skips cost zero.
Its mainnet mode rejects both signing switches. Keys remain local; nothing is
added to GitHub Secrets. An unattended mainnet posting policy is a separate
approval, not inherited from the Onyx schedule.

An approved price command expires with its source evidence: never execute it
after the 120-second batch limit or with stale source timestamps. If approval
arrives later, fetch again, show the new exact command and wait for a new yes.
Approval of an old literal price never authorizes inventing or reusing a price.

Measure mainnet block time before choosing polling minutes. Keep three samples
fresh so one missing key still leaves quorum 2; never let an aggregate hide an
expired signer. Re-fetch quotes after 120 seconds. Preserve and reconcile unknown
outcomes; no automatic broadcast retry. Each future printed Submit command
currently offers20M gas/0.025 GNOT fee/max0.1 storage, pending the real rehearsal
measurements and later mainnet approval.

## Web activation

The app checks the mainnet chain and exact `live` metadata for all three paths.
Only then does Mainnet appear alongside Onyx Live/Demo. Selection uses
`?network=mainnet&instance=live`, RPC routes pinned to mainnet, gnoland-1 Adena
requests, separate wallet/draft/activity persistence, oracle quorum 2 and the
actual scalar attestation API. Mainnet exposes no Demo toggle or test faucet
strip. Onyx remains available. Deploying the web does not deploy a realm.

After mainnet is live, perform read-only Vercel checks for source/quorum/network,
URLs/reload, fresh no-trove account and mobile layout before any separately
approved real-money wallet transaction. Until then the option stays hidden.

### Final local storage regression check

The final local Gno suite passed 379 tests, including13 oracle unit tests plus
2 serialized-storage filetests and their rehearsal copies. Three initial posts
produce a 21-byte net oracle storage change;300 overwrites produce30 bytes.
The golden VM storage assertions guard against introducing stored sample
history. These are local VM net deltas, not Onyx activation charges or claimed
mainnet gas/storage receipts. Production oracle code remains unchanged from the
pending Onyx submission. Web lint/build and 193 unit tests pass; each of three
engines passed 13 scenarios on the deployed Vercel app.
