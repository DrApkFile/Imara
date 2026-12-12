# MN0 — mainnet reality check

Read-only observations, December 12, 2026 UTC. No mainnet transaction was signed
or broadcast. MN1 now implements the approved oracle locally; the historical
MN0 observations and original budget below remain preserved for comparison.
See [MAINNET_RUNBOOK.md](MAINNET_RUNBOOK.md) for the current build and approval gates.

## Chain, deployer and balance

RPC **https://rpc.gno.land:443**, chain **gnoland-1**, gnoweb **https://gno.land**.
Observed node build `v1.8.1`, height **2,221,323**, block timestamp
`2026-12-12T03:42:18.122377153Z`, `catching_up=false`.

Required future deployer: **imara-dev**,
`g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh`.
The balance query returned **`""`**, an empty coin set: **0 mainnet GNOT**.
The account query returned `null`. Onyx balances cannot pay mainnet costs.
Raw [status](../evidence/mainnet/status.json),
[balance](../evidence/mainnet/balance.json),
[account](../evidence/mainnet/mainnet-account.json).

Every future mainnet broadcast requires showing the **exact command, gas fee,
gas wanted and maximum deposit**, then waiting for the user's explicit **yes**.
MN0 authorizes no mainnet broadcast or unattended posting schedule.

## Exact dependency results

Actual `vm/qfile` queries against the mainnet RPC above. Available packages
returned newline-separated file lists; unavailable packages returned
`/vm.InvalidPackageError`, null data and “package … is not available”.
Full responses, decoded data and query URLs are retained in the linked evidence.

| Mainnet path | Result | Evidence |
|---|---|---|
| `gno.land/r/g1sp8hfpueqz79vydmjya3kzk5rx7pen2pu5nwt0/clarion/oracle/v3` | **Unavailable**, `/vm.InvalidPackageError` | [1](../evidence/mainnet/dependency-1.json) |
| `gno.land/p/nt/grc20/v0` | Available: includes `token.gno`, `types.gno`, `tellers.gno`, `gnomod.toml` | [2](../evidence/mainnet/dependency-2.json) |
| `gno.land/r/nt/grc20reg/v0` | Available: `gnomod.toml`, `grc20reg.gno`, `grc20reg_test.gno` | [3](../evidence/mainnet/dependency-3.json) |
| `gno.land/p/nt/avl/v0` | Available: includes `node.gno`, `tree.gno`, `gnomod.toml` | [4](../evidence/mainnet/dependency-4.json) |
| `gno.land/p/moul/txlink/v0` | Available: `gnomod.toml`, `txlink.gno`, `txlink_test.gno` | [5](../evidence/mainnet/dependency-5.json) |
| `gno.land/r/gnoswap/pool` | Available: includes `pool.gno`, `proxy.gno`, `oracle.gno`, `gnomod.toml` | [6](../evidence/mainnet/dependency-6.json) |
| `gno.land/r/gnoland/wugnot` | Available: `gnomod.toml`, `wugnot.gno`, `z0_filetest.gno` | [7](../evidence/mainnet/dependency-7.json) |

A second Clarion `vm/qpkgmeta_json` query returned **`status:"absent"`**,
confirming it is not merely awaiting activation.
[Metadata response](../evidence/mainnet/clarion-metadata.json).

Existence does not prove pool liquidity or compatibility of a future complete
mainnet build. The missing Clarion import blocks deploying unmodified live v2.

Reproduce without signing:

```sh
gnokey query bank/balances/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh -remote https://rpc.gno.land:443
gnokey query vm/qfile -data gno.land/p/nt/grc20/v0 -remote https://rpc.gno.land:443
gnokey query params/bank:p:restricted_denoms -remote https://rpc.gno.land:443
```

## Native transfer restrictions

**The chain-wide denomination lock is currently off:** the live parameter
`bank:p:restricted_denoms` returned **`[]`**, without an RPC error.
[Current response](../evidence/mainnet/restricted-denoms.json).

The actual RPC `/genesis` was streamed and parsed to completion. Its selected
metadata/parameters are retained in [genesis-summary.json](../evidence/mainnet/genesis-summary.json).
Launch was `2026-09-12T15:00:00Z`, chain `gnoland-1`; genesis restricted
`ugnot` and listed **91** exempt addresses. The first bounded download exceeded
25 MB; the subsequent streaming parse avoided storing millions of balance rows.
The genesis lock implements Constitution §126, which initially limits transfers
to whitelisted addresses. It is historical, whereas the live parameter is empty.
See the official [genesis build specification](https://github.com/gnolang/gno/blob/v1.8.1/misc/deployments/mainnet.gno.land/README.md)
and [Constitution](https://github.com/gnolang/gno/blob/v1.8.1/docs/CONSTITUTION.md).

| Native transfer path | Enforcement and current implication |
|---|---|
| `bank.MsgSend` | Bank handler calls the normal `SendCoins`; empty restricted-denomination list passes the lock check. |
| `MsgCall.Send` into a realm, observed by `unsafe.OriginSend()` | VM keeper transfers the envelope with the same bank keeper. Reading `OriginSend()` does not bypass restrictions or vesting. |
| `banker.BankerTypeRealmSend` out of a realm | VM SDK banker calls normal bank `SendCoins`, with the realm as sender. Currently no denomination-lock exemption is required. |

Release-pinned primary sources: [MsgSend handler](https://github.com/gnolang/gno/blob/v1.8.1/tm2/pkg/sdk/bank/handler.go),
[bank keeper, restrictions and vesting](https://github.com/gnolang/gno/blob/v1.8.1/tm2/pkg/sdk/bank/keeper.go),
[VM MsgCall](https://github.com/gnolang/gno/blob/v1.8.1/gno.land/pkg/sdk/vm/keeper.go),
[SDK banker](https://github.com/gnolang/gno/blob/v1.8.1/gno.land/pkg/sdk/vm/builtins.go).
The official [gnokey guide](https://docs.gno.land/users/interact-with-gnokey/)
documents `-send`, `-max-deposit` and message types.

This is a read-only parameter/code conclusion, not a mainnet transfer receipt.
Sender vesting, spendable balance, session limits and contract checks still
apply. A future lock could block a non-whitelisted realm's withdrawal even if
the depositor were exempt. Gas/storage charging has separate rules and does
not establish that collateral transfers bypass restrictions.

## Deployment budget

Live mainnet storage price is **`"100ugnot"` per byte**, matching Onyx's measurement
basis. Submission policy is **`"inert"`** (approval/activation required), and
inert submission charge is **`""`** (off). Exact [storage price](../evidence/mainnet/storage-price.json),
[policy](../evidence/mainnet/submission-policy.json),
[charge](../evidence/mainnet/mainnet-inert-charge.json).
Other retained null-data probes for guessed parameter names are not interpreted
as supported parameters with zero values.

Use the recorded **10 GNOT deployment fee per package** for a conservative plan.
Historical commands requested **200,000,000 gas** and capped storage at
**100 GNOT**, which was a limit, not actual spend. A later reviewed simulation
may justify smaller fees and caps; no such mainnet quote is claimed here.

| Item | Recorded Onyx gas used | Storage basis, GNOT | Planned fee, GNOT | Subtotal | Including 30% buffer |
|---|---:|---:|---:|---:|---:|
| mathx/v1 | 11,392,765 | 1.283100 measured: 12,831 bytes | 10 | 11.283100 | 14.668030 |
| Imara, v2 source | 117,120,661 | 13.508600 observed v2 storage: 135,086 bytes | 10 | 23.508600 | 30.561180 |
| New minimal oracle | **—**, not built | 1.000000 provisional allowance | 10 | 11.000000 | 14.300000 |
| **Total** | — | **15.791700** | **30** | **45.791700** | **59.529210** |

**Round the deploy-only target to 60 mainnet GNOT. Current shortfall: 60 GNOT.**
No transfer or deployment is authorized by this estimate.

Evidence: [mathx deposit](../evidence/spikes/L2-mathx-storage.log),
[deployment receipts](../evidence/DEPLOYMENTS.md),
[v2 storage](../evidence/mainnet/onyx-v2-storage.json),
[v2 block receipt](../evidence/mainnet/onyx-deploy-block.json).
The v2 storage query includes later state, so it is a conservative planning
proxy, not a claimed fresh-deployment deposit. A historical-height query timed
out and is retained. The oracle allowance is approximately twice the measured
hello realm's 0.494700 GNOT, and 2.4 times the price-check adapter's 0.415000
GNOT. Its gas and exact storage cannot be measured without the implementation
the user expressly deferred. Revise the estimate if that future build exceeds
this allowance. Gas fees are offered fixed fees, not gas-used figures.

Budget excludes collateral, liquidity/GnoSwap creation fees, funding transfers,
initial attester records and ongoing oracle gas. Overwrite-only storage avoids
unbounded history growth; it does not make gas or initial allocation free.

## Proposed permanent paths

All are in the required deployer's address namespace, needing no name registration:

1. `gno.land/p/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/mathx/v1`
2. `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/oracle/v1`
3. `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2`

All three currently return `/vm.InvalidPackageError`:
[mathx](../evidence/mainnet/proposed-1.json),
[oracle](../evidence/mainnet/proposed-2.json),
[protocol](../evidence/mainnet/proposed-3.json).
The v2 name identifies the reviewed source, although this is its first mainnet
deployment. Network-qualified evidence must distinguish these from identical
textual Onyx paths. Paths are immutable after publication; fixes need a new
version. Proposed order: deploy/activate mathx and oracle, verify dependencies,
then seek separate approval for the protocol. Queries do not reserve paths.

## Minimal Imara oracle: design draft only

Compile three distinct fixed mainnet attester addresses into the realm. Choose
them in a later reviewed setup; do not automatically reuse Onyx attester keys.
The explicitly required imara-dev deployer is separate from these identities.
State is a fixed array of three `(price int64, height int64, set bool)` records.
No AVL, sample history, aggregate snapshots, source URL storage, stake ledger or
admin price setter. Events are emitted but not indexed into in-realm history.
Fixed keys mean losing two keys permanently freezes this oracle version.

Proposed crossing API: `Submit(cur realm, symbol string, price int64)`.
Authenticate only `cur.Previous().Address()` against the fixed three, reject
attached coins and require a user call. Accept only `GNOT/USD`, with
`10000 <= price <= 1000000000000` in eight-decimal USD/GNOT. Overwrite only the
caller's record at `runtime.ChainHeight()`. Emit stable attester/price/height keys;
bound loops by three; use a closed set of error codes. No trusted address argument
or cached caller realm. Follow the repository security/interrealm guidance.

Exactly Clarion-compatible read signature:

```gno
func GetPrice(symbol string) (price int64, attestersCounted int, ok bool)
```

Fresh means set, nonfuture height and age ≤ `MaxAgeBlocks`; initial draft is
**900 blocks**, with heartbeat timing calibrated on actual mainnet block times.
Select only fresh records and require **2 of 3**. Three prices: sorted middle;
two prices: floor arithmetic mean, computed as `a + (b-a)/2` after sorting.
Unknown symbol or insufficient fresh quorum returns unavailable with price zero
and the actual count; never retain an expired aggregate as a usable fallback.
All iteration/storage is bounded. Sane bounds prevent arithmetic overflow.

**Integration caveat:** existing v2 `OracleMinAttesters=3` and `validClarion`
enforce three. The API permits an import-path-only adapter change, but actual
2-of-3 operation also requires a reviewed **mainnet minimum-attester constant of
2**. Never pretend two samples are three. Update source labels and frontend
Clarion-specific health queries/quorum assumptions in a later mainnet build.
The current PRD/Onyx requirement stays three; no contract code changes in MN0.

Unavailable price preserves v2 frozen behavior: OpenTrove, Borrow, WithdrawColl,
Liquidate and Redeem refuse; Repay, AddColl, CloseTrove, SP and Savings remain
available. The minimal oracle need not implement Clarion's other read APIs;
mainnet web health reads must use the API actually implemented.
Quorum two tolerates one unavailable key, not two colluding keys. A malicious
signer paired with only one honest fresh signer can influence their mean.
Three team-run keys are not independent operators; disclose the common collector
and operator trust assumptions.

Future bot changes, not enabled by MN0:

- Separate explicit configuration pinned to `gnoland-1`, mainnet RPC, new realm
  and approved signer addresses. Verify chain/sync, source identity, quorum,
  freshness and balances before signing; no silent environment chain switch.
- Keep real market median/outlier filtering, at least three attempted providers,
  at least two retained fresh providers, asset/timestamp checks and source logs.
  No manual or cached market price. Floor to eight decimals.
- Proposed deviation-or-heartbeat policy: post when movement reaches **0.5%**
  relative to that signer's on-chain price, or its age approaches a conservative
  heartbeat, initially **450 blocks** within a 900-block limit. Measure mainnet
  blocks before selecting minutes; include queue/confirmation delay margin.
  A poll itself is read-only and costs no transaction gas.
- Track each key separately so a recent aggregate cannot hide an expiring signer.
  Keep all three within heartbeat so one outage leaves quorum two. Re-fetch
  market data if quotes expire during submission. Same-batch shared prices must
  still come from the real independently fetched market quorum.
- Measure first-record storage and subsequent overwrite gas before publishing
  an operating daily budget. No measured cost exists for this unbuilt oracle.
  Preserve an intent record; reconcile unknown outcomes before retrying.
- Each mainnet broadcast still needs exact-command/gas/max-deposit review and
  explicit yes. Enabling an unattended mainnet bot needs a separately agreed
  approval policy; Onyx workflow authorization does not authorize it.

Future tests: unauthorized/forged caller, attached coins, zero/one-sample freeze,
two/three medians, overwrite, stale boundary/future height, bounds/overflow,
constant storage over many posts, plus existing protocol invariants using the
new mainnet configuration.

Existing Gno suite: **243 tests passed**, with actual output in
[gno-tests.log](../evidence/mainnet/gno-tests.log). It is not a test result for the
unbuilt mainnet oracle. Existing deployed contracts remain on Onyx.

## MN1 checkpoint — local build and incomplete Onyx rehearsal

The approved oracle and generated mainnet variant now exist in
`gno/r/imara/oracle` and `gno/r/imara/mainnet`. The generator preserves v2
protocol logic except the approved oracle import, source labels and quorum2.
New local mainnet signer identities are listed in MAINNET_RUNBOOK.md; each
private backup passed recovery verification. No key is uploaded and no mainnet
transaction is signed or broadcast.

Initial full validation:375 Gno tests including generated rehearsal copies,
193 web tests and3 preparation tests; later MN1 evidence/logs supersede these
initial counts. First oracle submission on Onyx:13,547,043 gas, fee0.025 GNOT,
height1805481, hash `n5E3E/kLish/tj2vb5F+vxYYWIRDakLDXYrQu+Lh++Y=`.
The package is currently inert while the approver reports degraded (last checker
pass05:11:28 UTC). Admission gas is measured; activation/initial storage and
post/overwrite storage are **—**. The ordered protocol rehearsal cannot continue
until the oracle is enabled. Failed simulation and service reads are retained.

Revised provisional planning estimate, using cheaper fees demonstrated on Onyx:

| Item | Gas basis | Storage basis, GNOT | Offered fee | Subtotal | With30% buffer |
|---|---:|---:|---:|---:|---:|
| mathx/v1 |11,392,765 historical actual |1.283100 historical actual |0.025 |1.308100 |1.700530 |
| oracle/v1 |13,547,043 admission actual |2.000000 **allowance**, activation pending |0.025 |2.025000 |2.632500 |
| mainnet v2 |117,120,661 historical Onyx v2 |13.508600 historical populated-v2 proxy |0.250 |13.758600 |17.886180 |
| **Total** |— |16.791700 |0.300 |17.091700 |**22.219210** |

Round this provisional deploy-only estimate to **23 mainnet GNOT**. It is not
the fully measured rehearsal budget requested: missing activation/call costs
remain pending the external approver. The proposed commands instead reserve
maximum storage of2+2+20 GNOT, plus0.300 GNOT fees:24.300 maximum,31.590 with30%
buffer, so **32 GNOT** is the conservative command-cap funding target.
A future3 GNOT signer startup allocation plus0.0075 transfer fees raises that
planning target to **36 GNOT** rounded; collateral/ongoing oracle fees remain
separate. Do not transfer or spend based on this document without approval.

The mainnet planner shares the real market collector, reads each own sample and
plans on0.5% movement or450-block age; it refuses all mainnet signing switches.
The web checks gnoland-1 and exact live metadata for mathx/oracle/protocol before
showing Mainnet. Absent/inert paths keep it hidden. No Demo or test faucet is
shown in mainnet mode. Recompute the budget from actual activation and rehearsal
receipts before requesting any mainnet deployment approval.

### Measured budget from the local-node rehearsal, 2026-12-12

**Local-node numbers, not on-chain receipts.** gno.land v1.8.1 (commit
296f29ac), one local validator, mainnet's recorded vm/auth params (storage
price 100 ugnot/byte, inert submission policy, no inert charge), a local key as
package approver, and throwaway keys in place of imara-dev and the three
mainnet signers (same address length, so byte counts are unchanged). Evidence:
[evidence/local-rehearsal/](../evidence/local-rehearsal/README.md).

| Item | Submit gas used | Offered fee, GNOT | Storage at activation | Storage, GNOT | Subtotal, GNOT |
|---|---:|---:|---:|---:|---:|
| mathx/v1 | 11,380,901 | 0.025 | 12,831 B | 1.283100 | 1.308100 |
| oracle/v1 | 15,644,906 | 0.025 | 11,504 B | 1.150400 | 1.175400 |
| v2 protocol, staged | 128,958,916 | 0.250 | 127,180 B | 12.718000 | 12.968000 |
| **Deploy total** | | **0.300** | **151,515 B** | **15.151500** | **15.451500** |

With a 30% buffer the deploy needs **20.09 GNOT; round to 21 GNOT** (down from
the provisional 23). The command caps (20M/20M/200M gas, 2/2/20 GNOT storage)
all cover the measured values. Storage is not escrowed at submit under the
inert policy: it is taken from imara-dev when each package is enabled, so the
21 GNOT must still be there at activation time. The mainnet gas price moves
with demand (initial 1 ugnot per 1,000 gas); the offered fees assume 0.00125
ugnot per gas and should be checked against the live price before submitting.

Signer start-up: a first post measured about 2.46M gas and 17 bytes for the
first signer, 2 bytes for each other (21 bytes in all); an overwrite measured
about 2.15M gas and 0 bytes. At the planned 20M gas / 0.025 GNOT per post, each
1 GNOT signer allowance covers about 39 posts. Asking 3M gas and 0.00375 GNOT
per post would cover about 260; that change is not made here.

Planning totals: deploy **21 GNOT** + signer start-up 3.0075 GNOT = **24 GNOT**
(previously 36). A funded mainnet walkthrough of the rehearsal plan (open with
100 GNOT and 2 IMD, AddColl, 0.5 IMD to each vault, withdraw, redeem 0.01 IMD)
measured about 1.8 GNOT in fees and net storage on top of the 100 to 101 GNOT
of collateral, which stays the user's.

Two corrections came out of the run. The protocol directory's `[[replace]]`
makes the chain refuse it ("development packages are not allowed"), so it is
now uploaded from a staged copy (`scripts/mainnet/stage-deploy.py`, also used
by `scripts/deploy-onyx.sh`). And OpenTrove stores 10,165 bytes (1.0165 GNOT),
so protocol calls now request a 2 GNOT storage cap instead of 1.

### Final local storage regression check

The final local Gno suite passed379 tests, including13 oracle unit tests plus
2 serialized-storage filetests and their rehearsal copies. Three initial posts
produce a21-byte net oracle storage change;300 overwrites produce30 bytes.
The golden VM storage assertions guard against introducing stored sample
history. These are local VM net deltas, not Onyx activation charges or claimed
mainnet gas/storage receipts. Production oracle code remains unchanged from the
pending Onyx submission. Web lint/build and193 unit tests pass; each of three
engines passed13 scenarios on the deployed Vercel app.


### MN1 final operating checkpoint, 2026-12-12 16:08 UTC

Oracle metadata still reports inert/pending package approver. Therefore real
market posts to the rehearsal oracle, protocol deployment and ordered protocol
actions remain pending. No measured activation storage or fully measured final
deploy budget is claimed. Mainnet imara-dev balance0 GNOT; Onyx219.828254 GNOT.
No mainnet transaction was signed or broadcast.

The independent GitHub Vercel observer failed the continuous healthy-hour check
with31 unhealthy samples out of90; final real Vercel screenshots nonetheless
showed an available three-attester price. This is an RPC operating limitation,
not evidence of a completed hour. See
[final evidence](../evidence/external-trigger/VERIFICATION.md).
