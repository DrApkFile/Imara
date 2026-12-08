# REALITY_SPIKES

Researched: 2026-12-08
Method: read the source code of gnolang/gno (master, v1.8.1 era), gnoswap-labs/gnoswap
(commit bd08145, 2026-11-30) and angelraph/clarion. The research workspace could NOT reach
the Onyx RPC, so anything that needs the live chain is marked **LIVE: UNVERIFIED** and is
listed in `scripts/live-spikes.md` for Codex to run on day 1.

Status key: PASS-SRC = confirmed from source code · LIVE: UNVERIFIED = must be checked on chain.

| ID | Question | Result | Implication for Imara |
|---|---|---|---|
| S1 | Deploy + review queue on Onyx | LIVE: UNVERIFIED | Deploy a hello realm on day 1 and time it. Deploy Imara by day 5 at the latest. |
| S2 | Can Imara read GNOT/USD from Clarion? | PASS-SRC (API) · LIVE: UNVERIFIED (feed seeded?) | Use Clarion oracle v3 behind an adapter. Fail closed when it returns ok=false. |
| S3 | Can we create an IMD/GNOT pool on GnoSwap? | PASS-SRC (rules) · LIVE: UNVERIFIED (fee value, GNS cost) | Yes, if IMD is registered in grc20reg and we pay the pool creation fee in GNS. Done by script, not by the Imara realm. |
| S4 | GRC20 with a mint authority only Imara can use | PASS-SRC | `grc20.NewToken(..., cur)` returns a `*PrivateLedger`; keep it unexported inside the realm. |
| S5 | Safe GNOT in/out | PASS-SRC | Deposits: `cur.Previous().IsUserCall()` + `unsafe.OriginSend()`. Payouts: `banker.NewBanker(banker.BankerTypeRealmSend, cur)`. |
| S6 | Clock for staleness | PASS-SRC | `runtime.ChainHeight()`. Onyx block time ≈ 3.9 s (Clarion params comment). |
| S7 | Big-number maths | PASS-SRC | No `math/big` in Gno stdlibs. Use `math/bits.Mul64`/`Div64` for exact 128-bit mulDiv (implemented in `gno/p/imara/mathx`). |

---

## S2 Clarion oracle (detail)

- Source: `r/clarion/oracle_v3/oracle.gno`, module
  `gno.land/r/g1sp8hfpueqz79vydmjya3kzk5rx7pen2pu5nwt0/clarion/oracle/v3`.
  (The README's older path `g14ypw.../clarion/oracle` is v1; do not use it.)
- Read API (plain, non-crossing, free to call from another realm):
  `GetPrice(symbol string) (price int64, attestersCounted int, ok bool)`
  `GetPriceAt(symbol string, height int64) (price int64, publishedAt int64, ok bool)`
- Units: 8 decimals. `120_000_000` = $1.20 per GNOT.
- Freshness is enforced inside Clarion: only samples younger than `FreshBlocks` (900 blocks,
  ≈1 hour) count, and `ok=false` below `Quorum` (3) fresh attesters.
- Anyone can become an attester by staking `MinStake` (10 GNOT) and calling
  `Submit(cur, "GNOT/USD", price)`. Liars can be slashed (10% band from the median).
- **Their README says no GNOT/USD feed was seeded yet.** If still true on day 1, Imara needs
  three honest attesters. We can run them (3 keys × 10 test GNOT) with a bot that posts the
  real GNOT/USD market price. That is honest and helps Clarion too, but it means our team
  controls the feed on testnet: say so in the README.
- **Never push fake prices into Clarion for our demo.** It is a shared oracle and fake prices
  get slashed. The liquidation demo runs on a separate, clearly labelled demo instance of
  Imara whose price source is a demo feed (see PRD §Oracle).

LIVE checks: does `ListFeeds()` include GNOT/USD? Does `GetPrice("GNOT/USD")` return ok=true?
Can a test realm import the oracle and read it (gas)?

## S3 GnoSwap pool (detail)

- `gno.land/r/gnoswap/pool.CreatePool(cur, token0Path, token1Path, fee uint32, sqrtPriceX96 string)`.
- Both tokens must be registered: `common.MustRegistered(...)` checks
  `gno.land/r/nt/grc20reg/v0`. Imara registers IMD with
  `grc20reg.Register(cross(cur), token, "")` in its `init()`.
- Pool creation fee: default `100_000_000` = **100 GNS** (6 decimals), taken with
  `gns.TransferFrom` from the caller, so the caller must hold and approve GNS.
  Get test GNS by swapping test GNOT (wrap to wugnot first) on GnoSwap's Onyx app.
- GNOT side uses wrapped GNOT: `gno.land/r/gnoland/wugnot`.
- Another entrant measured ~128M gas for a router swap: budget `-gas-wanted 200000000`.

LIVE checks: real fee on Onyx (`pool.GetPoolCreationFee`), real realm paths, whether
`gno.land/r/nt/grc20reg/v0` exists on Onyx, gas for CreatePool + Mint position.

## S4 GRC20 (detail)

- Package: `gno.land/p/nt/grc20/v0`. Registry: `gno.land/r/nt/grc20reg/v0`.
- `func NewToken(name, symbol string, decimals int, id seqid.ID, rlm realm) (*Token, *PrivateLedger)`
- Ledger methods: `Mint(addr, amount)`, `Burn(addr, amount)`, `Transfer`, `TransferFrom`, `Approve`.
- Tellers: `tok.CallerTeller()` (via ledger), `tok.RealmTeller(_, cur)`, `tok.ReadonlyTeller()`.
- Rule: the `*PrivateLedger` must never be exported or returned. Only Imara's own code mints/burns.

## S5 Coins (detail)

From `examples/gno.land/r/demo/defi/atomicswap/atomicswap.gno`:
```go
if !cur.Previous().IsUserCall() { panic(...) }   // only a direct maketx call
sent := unsafe.OriginSend()                       // coins attached to the tx
b := banker.NewBanker(banker.BankerTypeRealmSend, cur)
b.SendCoins(pkgAddr, to, sent)
```
Both checks are required together: a MsgRun script or an intermediate realm can otherwise
make `OriginSend()` describe coins that did not land in our realm.
Consequence: OpenTrove / AddColl must be direct user calls (fine: Adena's DoContract
with `send` is a MsgCall).

## S6–S7

- `runtime.ChainHeight()` in `chain/runtime`. No reliable wall-clock assumptions.
- `math/bits.Mul64` and `Div64` exist (`gnovm/stdlibs/math/bits/bits.gno`). `p/onbloc/uint256`
  also exists in examples but is not needed.
- Magnitudes: total GNOT supply 1.333e15 ugnot × price 1e8 scale ≈ 1.3e23, which overflows
  int64 (9.2e18). Every multiply-then-divide must go through `mathx.MulDiv`.


## Live results

### 2026-12-08 — L0 preparation and required faucet stop

Recorded 2026-12-08T08:25:43.973021+00:00. Scope: L0–L7 only. No protocol implementation, Clarion price submission or pool creation. All transaction hashes, gas used and deposits below are `—`: no transactions were broadcast.

#### L0 — PASS (installation and key); funding/address substitution PENDING

`gno` and `gnokey`: v1.8.1. `gnodev`: v1.8.1 release build, verified with help and Go build metadata. Source checkout: `296f29ac3a70e2110bdc84c0975aa43625b31132`. Details in [TOOLCHAIN.md](TOOLCHAIN.md).

Commands (project root unless stated; `~/.gno/bin` added to PATH for test attempts):

```sh
curl --fail --location --silent --show-error https://raw.githubusercontent.com/gnolang/gno/master/misc/install.sh -o evidence/spikes/L0-install.sh
sh evidence/spikes/L0-install.sh
git ls-remote --tags --refs https://github.com/gnolang/gno.git 'v1.*'
sh evidence/spikes/L0-install.sh --version v1.8.1
git clone --depth 1 --branch v1.8.1 https://github.com/gnolang/gno.git "$HOME/.gno/src"
~/.gno/bin/gno version
~/.gno/bin/gnokey version
~/.gno/bin/gnodev version
go version
~/.gno/bin/gnodev --help
~/.gno/bin/gnodev local --help
go version -m ~/.gno/bin/gnodev
git -C ~/.gno/src rev-parse HEAD
~/.gno/bin/gnokey list
~/.gno/bin/gnokey add -nobackup -insecure-password-stdin imara-dev
```

The last command received a generated passphrase twice through a subprocess stdin pipe; the passphrase is stored privately outside the project, never in command arguments or evidence. Public address: `g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh`.

Raw installation output: `evidence/spikes/L0-install.log` (FAIL: GitHub API HTTP 403/rate limit), `L0-install-v1.8.1.log` (PASS, checksums verified), `L0-release-tags.log`, `L0-source-install.log`, `L0-key-create.log`, and version/build logs in that directory. `L0-command-records.json` records exact verification/key commands and exit codes. A sandboxed `git ls-remote` initially failed DNS resolution; the unrestricted retry succeeded.

Surprises: binaries alone lacked a usable local standard-library source root; installed the matching source checkout and wrote `~/.gno/env.sh`. My `gnodev version` verification attempt mistakenly invoked local development mode; it failed before starting a node. Its output is retained in `L0-versions.log`, with the automatically generated public local-dev fixture mnemonic redacted. No Imara key material was printed.

Tx hash: —. Gas used: —. Deposit: —. Faucet funding and `scripts/set-address.sh` are intentionally deferred until the human funds the address, per the requested STOP.

#### L2 — FAIL (local setup attempts); on-chain check NOT RUN

First required command:

```sh
gno test gno/p/imara/mathx
```

Exit 1: `gnowork.toml file not found in current or any parent directory and gnomod.toml doesn't exists in current directory`. Output: `evidence/spikes/L2-mathx-test-first.log`.

Then, working directory `gno/p/imara/mathx`:

```sh
gno test .
```

Exit 1: `expected user package path for "MPUserAll" but got "gno.land/p/DEPLOYER_ADDR/imara/mathx/v1"`; `FAIL: 1 build errors, 0 test errors`. Output: `evidence/spikes/L2-mathx-test-module.log`. No tests executed; no passing test count is claimed. No maths behaviour or tests changed. Rerun after address substitution with GNOROOT configured.

Tx hash: —. Gas used: —. Deposit: —.

### Interim summary at faucet stop

| Spike | Result | Implication for Imara |
|---|---|---|
| L0 Toolchain/key | PASS installation/key; funding and address substitution pending | Fund `g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh` on Onyx before continuing. |
| L1 Deploy timing | NOT RUN | Callable delay and review queue remain unverified. |
| L2 mathx | FAIL local setup; deployment not run | Replace placeholder after funding and rerun tests before deployment. |
| L3 Clarion | NOT RUN | Feed availability and cross-realm read remain unverified. |
| L4 GRC20 registry | NOT RUN | Registration key and mint path remain unverified live. |
| L5 GnoSwap | NOT RUN | Live fee and paths remain unverified; no pool created. |
| L6 GNOT custody | NOT RUN | Live deposits, payouts and MsgRun rejection remain unverified. |
| L7 Block time | NOT RUN | No paired ChainHeight samples collected. |

Commit deferred until the spikes finish. Initial `git status --short --branch` failed because this project directory has no Git repository metadata; resolve before the requested results commit.


### 2026-12-08 — funded live run (L0–L6)

This supersedes the interim faucet-stop statuses above. Network: `onyx-1`, RPC `https://rpc.onyx.testnets.gno.land:443`. Only throwaway spike realms and the existing pure math package were deployed. The protocol skeleton was not built or deployed; its module path was substituted by the explicitly requested address script. No Clarion staking/submission, GNS approval/swap or pool creation was performed.

Every recorded command below has raw stdout/stderr in `evidence/spikes/<label>.log` and an adjacent JSON record containing argv, cwd, timestamps, exit code, GNOROOT and elapsed time. Failed attempts are retained. Query responses do not expose execution gas or a transaction hash: those fields are **—**, never zero estimates. Hashes below are the CLI's exact base64 hashes.

#### L0 — PASS

Funding query confirmed **300000000ugnot (300 GNOT)**. Ran the address script, added the empty workspace marker required by this toolchain, and configured explicit Onyx dependency downloads. All tools are v1.8.1; see TOOLCHAIN.md. Final available account balance after L0–L6: **244835000ugnot** (`L0-final-balance.log`). The 1 GNOT custody deposit was fully returned.

Surprises and fixes: `set-address.sh` also substituted the placeholder check in `deploy-onyx.sh`, making the check reject the correct address. The deploy script now builds its placeholder from two string literals so the replacement cannot corrupt it. The script also normalizes local test paths with `./` and accepts the runner's opt-in stdin-signing flag. Default dependency downloads use mainnet; Clarion exists on Onyx, so explicit `gno mod download -remote-overrides gno.land=https://rpc.onyx.testnets.gno.land:443` was needed. Concurrent cold-cache test invocations failed with `modcache already locked`; retained these runs and retried after downloading dependencies.

Tx hash: —. Gas used: — (L0 local commands and read queries only).

#### L1 — PASS: deployment and activation queue observed

Path: `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/hello/v1`.

The submission was included at height **1708286**, block time **08:33:27.715277593Z** (`L1-hello-block.log`). GPAS recorded a passed verdict at **08:33:32Z**. A render query at **08:33:52.684–08:33:53.421Z** still returned package-not-found. `qpkgmeta_json` reported live by **08:34:13.677Z**. Thus, observed availability lag was bounded by roughly **25–46 seconds after submission inclusion**, rather than immediate on the passed verdict. The successful Increment transaction at height **1708305** and Render returning Counter 1 prove callability. The first successful ChainHeight query was completed at **08:34:32.799Z**. These are observation bounds, not an exact activation timestamp.

Onyx's `vm:p:code_submission_policy` is **inert**. Successful addpkg uploads source but does not make the package callable immediately. Status commands: `vm/qpkgmeta_json` with exact package path, `vm/qinertpaths` with a path prefix, and [GPAS lookup](https://gpas.latest.testnets.gno.land/?path=gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/hello/v1). `vm/qinert` was an invalid guessed endpoint; failure retained. GPAS can return HTTP 404 before indexing a new path, as seen on pricecheck.

Submission gas: **3162318**. Increment gas: **1898760**. Current realm storage deposit after increment: **494700ugnot** (`L1-hello-storage-live.log`). Addpkg under inert policy printed no storage fee; current qstorage is measured separately after activation. Implication: deploy early, track activation, and wait for live status before dependent deployments/calls.

#### L2 — PASS: 8 math tests and deployed 128-bit arithmetic

The requested literal `gno test gno/p/imara/mathx` failed during setup; after the workspace marker it still resolved the unprefixed argument as a stdlib import. The working command is `gno test -v ./gno/p/imara/mathx`: **8 tests passed** (`L2-mathx-relative.log`). No math behaviour or tests were changed.

Deployed path: `gno.land/p/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/mathx/v1`. Submission gas: **11392765**. Live `MulDiv(1333000000000000, 100000000000, 100000000)` returned **1333000000000000000, true**. Live qstorage: **12831 bytes, 1283100ugnot deposit (1.2831 GNOT)**. Deposit cap was 100000000ugnot; this is a cap, not the amount locked. Inert addpkg deferred initialization/storage charging to activation. Implication: overflow-safe math executes on Onyx and can be imported once activated.

#### L3 — PASS API/import/read; FAIL fresh GNOT/USD feed availability

Direct `ListFeeds()` returned **nil []string**. `GetPrice("GNOT/USD")` returned **0, 0, false**: no USD price is available. No price was manufactured or submitted.

Deployed `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/pricecheck/v1`, importing Clarion v3. Its Render reads the oracle and displays **Frozen: price unavailable**, 0 attesters, and Price: —. Its `Probe` only reads Clarion and emits an event from the spike realm; it does not call Clarion.Submit. A successful Probe transaction returned the same unavailable result through a cross-realm read, using **3641297 gas**. Submission gas: **3624774**. Current spike storage deposit: **415000ugnot**.

Implication: the adapter API works, but Imara's live price-dependent operations must remain frozen until an honest feed/quorum exists. Human decision on attesters remains outstanding.

#### L4 — PASS: private mint ledger and registry

Deployed `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/token/v1`. It creates **Imara Spike Dollar (ISD, 6 decimals)**, a throwaway token, and keeps its `*PrivateLedger` unexported. The deployer-only MintOne entry point derives the caller from `cur.Previous().Address()`.

Live registry key is **realmPath.ISD**, specifically `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/token/v1.ISD`. Full Token.ID is the key plus **.0000000**. The registry key omits the sequence suffix. Registry Render confirmed supply 0 after activation, then **1000000** after minting; the deployer's BalanceOf query also returned **1000000**.

Submission gas: **3940220**. Mint gas: **4941799**, storage fee **104300ugnot**. Current token-realm storage deposit after mint: **1284700ugnot** (does not include storage held by the shared registry). Implication: Imara can create and register its token while keeping mint authority private to the realm. This spike is not the protocol's IMD issuance logic.

#### L5 — PASS: read-only GnoSwap discovery

`GetPoolCreationFee()` returned **100000000**. GNS `Decimals()` returned **6**, so the live fee is **100 GNS**. The deployer currently holds **0 GNS**. The active pool implementation path is `gno.land/r/gnoswap/pool/v1`. Its on-chain manager source calls GNS.TransferFrom against the creator and pool address for this fee; future pool creation requires holding 100 GNS and approving the pool to spend it, plus separate liquidity assets and native gas/storage funding. No approval or token acquisition was performed.

Confirmed live qfile paths:

| Component | Path |
|---|---|
| Pool proxy | `gno.land/r/gnoswap/pool` |
| Position | `gno.land/r/gnoswap/position` |
| Router | `gno.land/r/gnoswap/router` |
| GNS | `gno.land/r/gnoswap/gns` |
| Wrapped native token | `gno.land/r/gnoland/wugnot` |

Registry keys **gno.land/r/gnoswap/gns.GNS** and **gno.land/r/gnoland/wugnot.wugnot** were confirmed by registry Render. Surprise: wugnot's displayed decimals are **0**; its units are wrapped ugnot, so do not assume six token decimals from GNOT's display denomination. Failed exploratory GetCurrentVersion and allowance queries are retained; the correct version-path getter is GetImplementationPackagePath, and imported package aliases are not in scope in qeval expressions.

Tx hash: —. Gas used: —. Pool creation and position-mint gas: **— (not attempted, as requested)**. Implication: budget 100 GNS, use registered token keys, and verify wrapped-unit handling before later integration.

#### L6 — PASS custody and MsgRun refusal; live guard reachability limited

Deployed `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/vault/v1`. A direct Deposit with **1000000ugnot** succeeded; both ledger Total and native BankBalance became **1000000**. Deposit uses IsUserCall plus exactly one positive ugnot coin from OriginSend. Withdraw derives the caller, clears its accounting first, then sends using a fresh RealmSend banker.

Tried the actual `gnokey maketx run` with 1000000ugnot envelope, bypassing simulation so the network admission check ran. Onyx rejected it in **CheckTx**: `imara-dev is not authorized to send MsgRun; see the vm run_submitters param`. The live parameter contains only `g1aeddlftlfk27ret5rf750d7w5dume3kcsm8r8m`. **This did not reach the vault's IsUserCall guard**. No included transaction hash or execution gas was returned; both are —. The vault's ledger and bank balance remained 1000000. Do not claim a contract-level MsgRun rejection on Onyx from this attempt.

Withdraw returned the full **1000000ugnot** and both balances became **0**. Submission gas: **7313425**. Deposit gas: **4114024**; storage fee **104200ugnot**. Withdraw gas: **3896703**; storage refund **102700ugnot**, with `refund_withheld=false`. Current empty-realm storage deposit: **955900ugnot**. The account's remaining balance includes this refund.

Three local tests passed: custody/owner isolation, rejection of an indirect code realm, and rejection of empty/wrong-denom/multiple/zero sends. The indirect-realm test verifies the guard locally; it does not replace the unreachable live MsgRun guard test. Implication: direct user-call custody works; retain both guards even though Onyx currently restricts MsgRun globally.

#### Validation and Git

`gno test -v ./gno/...` passed: **11 tests total (8 math, 3 vault)**. The protocol skeleton, hello, pricecheck and token have no test files; none are counted as passing tests. `gno lint ./gno/...` passed. Raw logs: Lall-tests.log and Lall-lint.log. Each deployment also ran its target's gno test through deploy-onyx.sh.

The project initially had no .git directory. Initialized a local repository for the requested results commit, using the existing configured Git identity. No remote was added or publication attempted. The initial commit will necessarily include the supplied scaffold alongside the spike changes and evidence.

#### Transaction evidence (L0–L6)

| Action / raw log label | Exact transaction hash (base64) | Gas used | Height |
|---|---|---:|---:|
| L1-hello-deploy-retry | `1WEw1Vg4NFfLcwtElhksbIPtTEhupLinB/Addfws+BA=` | 3162318 | 1708286 |
| L1-increment | `MAq/kLRf3LffSE21dnEDDV1yOAhELOPNBlRysHA9DwI=` | 1898760 | 1708305 |
| L2-mathx-deploy | `z6H1Mf/i48HbedCcXi2MipvWM3BGz6rgtUdXkBcqLtY=` | 11392765 | 1708302 |
| L3-pricecheck-deploy | `JEo2gyoUSc1HtgGwI6XyeGyUY/0UqeVTXhlyep9gXyA=` | 3624774 | 1708360 |
| L3-pricecheck-probe | `o1ZQPP/Q/eISF2kGXjyyeDL6R72s5ZIryUsUr3VO8vo=` | 3641297 | 1708389 |
| L4-token-deploy | `QZK9I6y4Yqna0Y38pIQjIuxGK1IrcvM7dmyKGHsBKKI=` | 3940220 | 1708371 |
| L4-token-mint | `3gPbtzVj+TALQY+UFGPVZGOcn+eDQOfmEe3uTfX4hxg=` | 4941799 | 1708396 |
| L6-vault-deploy | `xVjXirJbtIkiNMTX+RlxSV2/JpWpytK5GcN2uW3vmuI=` | 7313425 | 1708380 |
| L6-vault-deposit | `nUZM+1HHYKCM4ZVe8YojoIf5gTgbKNL8mfloK8kmBgo=` | 4114024 | 1708403 |
| L6-vault-msgrun-refused | `—` | — | — |
| L6-vault-withdraw | `Lz13xbIz1d12WzfndsdJYJfU+8W6fEv6XKLIKKgkquk=` | 3896703 | 1708420 |

L6-vault-msgrun-refused is an expected failed admission attempt, not an included transaction. All successful addpkg submissions used the exact command form below, with the package-specific path and directory recorded in their JSON files and committed gnomod.toml:

```sh
gnokey maketx addpkg -insecure-password-stdin -pkgpath "$pkgpath" -pkgdir "$dir" -gas-fee 10000000ugnot -gas-wanted 200000000 -max-deposit 100000000ugnot -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev
```

The passphrase was supplied only through private stdin. The deploy script records successful submissions in evidence/DEPLOYMENTS.md.


#### L7 — PASS: two live ChainHeight samples about ten minutes apart

The deployed hello realm's Height function calls `runtime.ChainHeight()` directly. The first query returned **1708304**; the second returned **1708463**. The matching block headers, fetched from the Onyx RPC, give:

| Sample | ChainHeight | Block timestamp (UTC) |
|---|---:|---|
| First | 1708304 | 2026-12-08T08:34:28.077892611Z |
| Second | 1708463 | 2026-12-08T08:44:35.653981188Z |

Elapsed chain time: **607.576088577 seconds** (about 10 min 8 sec). Blocks: **159**. Measured mean: **3.8212 seconds/block**. This is one observed interval; it is not a guaranteed block-time constant. A 900-block freshness window would span about **57.32 minutes** at this rate. Keep protocol staleness logic in block heights. Raw output: L7-height-start.log, L7-height-end.log, L7-block-start.log, L7-block-end.log. Calculation inputs and output: L7-measurement.json. The earlier L7-height-first.log is a retained failed query while hello was still awaiting activation.

Tx hash: —. Gas used: — (read-only queries; no transaction broadcast).

#### Exact command index for the funded run

Commands were run from the project root using `PATH=~/.gno/bin:$PATH` and `GNOROOT=~/.gno/src`. For signing, the evidence runner supplies the private passphrase via stdin; deploy script runs also receive `IMARA_SPIKE_PASSWORD_STDIN=1`. Commands below are copied from the actual argv records, including failed attempts. Each comment names the matching .log/.json pair under evidence/spikes. Initial installation and unfunded test commands are recorded in the earlier L0/L2 sections.

```sh
# L0-funded (exit 0)
gnokey query bank/balances/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh -remote https://rpc.onyx.testnets.gno.land:443
# L0-set-address (exit 0)
bash scripts/set-address.sh g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh
# L2-mathx-funded (exit 1)
gno test gno/p/imara/mathx
# L2-mathx-relative (exit 0)
gno test -v ./gno/p/imara/mathx
# L5-fee (exit 0)
gnokey query vm/qeval -data 'gno.land/r/gnoswap/pool.GetPoolCreationFee()' -remote https://rpc.onyx.testnets.gno.land:443
# L3-price (exit 0)
gnokey query vm/qeval -data 'gno.land/r/g1sp8hfpueqz79vydmjya3kzk5rx7pen2pu5nwt0/clarion/oracle/v3.GetPrice("GNOT/USD")' -remote https://rpc.onyx.testnets.gno.land:443
# L3-feeds (exit 0)
gnokey query vm/qeval -data 'gno.land/r/g1sp8hfpueqz79vydmjya3kzk5rx7pen2pu5nwt0/clarion/oracle/v3.ListFeeds()' -remote https://rpc.onyx.testnets.gno.land:443
# L5-position-files (exit 0)
gnokey query vm/qfile -data gno.land/r/gnoswap/position -remote https://rpc.onyx.testnets.gno.land:443
# L3-clarion-files (exit 0)
gnokey query vm/qfile -data gno.land/r/g1sp8hfpueqz79vydmjya3kzk5rx7pen2pu5nwt0/clarion/oracle/v3 -remote https://rpc.onyx.testnets.gno.land:443
# L4-grc20-files (exit 0)
gnokey query vm/qfile -data gno.land/p/nt/grc20/v0 -remote https://rpc.onyx.testnets.gno.land:443
# L4-registry-files (exit 0)
gnokey query vm/qfile -data gno.land/r/nt/grc20reg/v0 -remote https://rpc.onyx.testnets.gno.land:443
# L5-router-files (exit 0)
gnokey query vm/qfile -data gno.land/r/gnoswap/router -remote https://rpc.onyx.testnets.gno.land:443
# L5-pool-files (exit 0)
gnokey query vm/qfile -data gno.land/r/gnoswap/pool -remote https://rpc.onyx.testnets.gno.land:443
# L5-wugnot-files (exit 0)
gnokey query vm/qfile -data gno.land/r/gnoland/wugnot -remote https://rpc.onyx.testnets.gno.land:443
# L5-gns-files (exit 0)
gnokey query vm/qfile -data gno.land/r/gnoswap/gns -remote https://rpc.onyx.testnets.gno.land:443
# L1-submission-policy (exit 0)
gnokey query params/vm:p:code_submission_policy -remote https://rpc.onyx.testnets.gno.land:443
# L1-hello-deploy (exit 1)
bash scripts/deploy-onyx.sh gno/r/spikes/hello imara-dev
# L1-hello-deploy-retry (exit 0)
bash scripts/deploy-onyx.sh gno/r/spikes/hello imara-dev
# L1-gpas-index (exit 0)
curl --fail --location --silent --show-error https://gpas.latest.testnets.gno.land
# L4-registry-source (exit 0)
gnokey query vm/qfile -data gno.land/r/nt/grc20reg/v0/grc20reg.gno -remote https://rpc.onyx.testnets.gno.land:443
# L5-pool-source (exit 0)
gnokey query vm/qfile -data gno.land/r/gnoswap/pool/pool.gno -remote https://rpc.onyx.testnets.gno.land:443
# L3-clarion-source (exit 0)
gnokey query vm/qfile -data gno.land/r/g1sp8hfpueqz79vydmjya3kzk5rx7pen2pu5nwt0/clarion/oracle/v3/oracle.gno -remote https://rpc.onyx.testnets.gno.land:443
# L5-gns-source (exit 0)
gnokey query vm/qfile -data gno.land/r/gnoswap/gns/gns.gno -remote https://rpc.onyx.testnets.gno.land:443
# L1-hello-storage (exit 1)
gnokey query vm/qstorage -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/hello/v1 -remote https://rpc.onyx.testnets.gno.land:443
# L1-hello-render (exit 1)
gnokey query vm/qrender -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/hello/v1: -remote https://rpc.onyx.testnets.gno.land:443
# L1-hello-inert (exit 1)
gnokey query vm/qinert -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/hello/v1 -remote https://rpc.onyx.testnets.gno.land:443
# L7-height-first (exit 1)
gnokey query vm/qeval -data 'gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/hello/v1.Height()' -remote https://rpc.onyx.testnets.gno.land:443
# L1-hello-meta (exit 0)
gnokey query vm/qpkgmeta_json -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/hello/v1 -remote https://rpc.onyx.testnets.gno.land:443
# L1-gpas-hello (exit 0)
curl --fail --location --silent --show-error 'https://gpas.latest.testnets.gno.land/?path=gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/hello/v1'
# L1-hello-gpas (exit 0)
gnokey query vm/qinertpaths -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh -remote https://rpc.onyx.testnets.gno.land:443
# L2-mathx-deploy (exit 0)
bash scripts/deploy-onyx.sh gno/p/imara/mathx imara-dev
# L7-height-start (exit 0)
gnokey query vm/qeval -data 'gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/hello/v1.Height()' -remote https://rpc.onyx.testnets.gno.land:443
# L1-increment (exit 0)
gnokey maketx call -insecure-password-stdin -pkgpath gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/hello/v1 -func Increment -gas-fee 100000ugnot -gas-wanted 20000000 -max-deposit 10000000ugnot -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev
# L3-pricecheck-test (exit 1)
gno test ./gno/r/spikes/pricecheck
# L4-token-test (exit 1)
gno test ./gno/r/spikes/token
# L6-vault-test (exit 1)
gno test ./gno/r/spikes/vault
# L2-mathx-live (exit 0)
gnokey query vm/qeval -data 'gno.land/p/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/mathx/v1.MulDiv(1333000000000000, 100000000000, 100000000)' -remote https://rpc.onyx.testnets.gno.land:443
# L0-onyx-dependencies (exit 0)
gno mod download -remote-overrides gno.land=https://rpc.onyx.testnets.gno.land:443
# L1-hello-render-live (exit 0)
gnokey query vm/qrender -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/hello/v1: -remote https://rpc.onyx.testnets.gno.land:443
# L2-mathx-storage (exit 0)
gnokey query vm/qstorage -data gno.land/p/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/mathx/v1 -remote https://rpc.onyx.testnets.gno.land:443
# L1-hello-storage-live (exit 0)
gnokey query vm/qstorage -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/hello/v1 -remote https://rpc.onyx.testnets.gno.land:443
# L5-pool-proxy (exit 0)
gnokey query vm/qfile -data gno.land/r/gnoswap/pool/proxy.gno -remote https://rpc.onyx.testnets.gno.land:443
# L3-L4-L6-lint (exit 0)
gno lint ./gno/r/spikes/pricecheck ./gno/r/spikes/token ./gno/r/spikes/vault
# L5-gns-decimals (exit 0)
gnokey query vm/qeval -data 'gno.land/r/gnoswap/gns.Decimals()' -remote https://rpc.onyx.testnets.gno.land:443
# L5-gns-balance (exit 0)
gnokey query vm/qeval -data 'gno.land/r/gnoswap/gns.BalanceOf(address("g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh"))' -remote https://rpc.onyx.testnets.gno.land:443
# L5-pool-state (exit 0)
gnokey query vm/qfile -data gno.land/r/gnoswap/pool/state.gno -remote https://rpc.onyx.testnets.gno.land:443
# L5-pool-version (exit 1)
gnokey query vm/qeval -data 'gno.land/r/gnoswap/pool.GetCurrentVersion()' -remote https://rpc.onyx.testnets.gno.land:443
# L6-vault-test-retry (exit 0)
gno test -v ./gno/r/spikes/vault
# L3-pricecheck-deploy (exit 0)
bash scripts/deploy-onyx.sh gno/r/spikes/pricecheck imara-dev
# L5-pool-upgrade-source (exit 0)
gnokey query vm/qfile -data gno.land/r/gnoswap/pool/upgrade.gno -remote https://rpc.onyx.testnets.gno.land:443
# L4-token-deploy (exit 0)
bash scripts/deploy-onyx.sh gno/r/spikes/token imara-dev
# L3-pricecheck-meta (exit 0)
gnokey query vm/qpkgmeta_json -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/pricecheck/v1 -remote https://rpc.onyx.testnets.gno.land:443
# L3-pricecheck-render (exit 1)
gnokey query vm/qrender -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/pricecheck/v1: -remote https://rpc.onyx.testnets.gno.land:443
# L5-pool-implementation (exit 0)
gnokey query vm/qeval -data 'gno.land/r/gnoswap/pool.GetImplementationPackagePath()' -remote https://rpc.onyx.testnets.gno.land:443
# L5-gns-allowance (exit 1)
gnokey query vm/qeval -data 'gno.land/r/gnoswap/gns.Allowance(address("g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh"), chain.PackageAddress("gno.land/r/gnoswap/pool"))' -remote https://rpc.onyx.testnets.gno.land:443
# L5-pool-v1-files (exit 0)
gnokey query vm/qfile -data gno.land/r/gnoswap/pool/v1 -remote https://rpc.onyx.testnets.gno.land:443
# L5-pool-v1-create (exit 0)
gnokey query vm/qfile -data gno.land/r/gnoswap/pool/v1/pool.gno -remote https://rpc.onyx.testnets.gno.land:443
# L5-token-registry (exit 0)
gnokey query vm/qrender -data gno.land/r/nt/grc20reg/v0:gno.land/r/gnoswap/gns.GNS -remote https://rpc.onyx.testnets.gno.land:443
# L3-gpas-pricecheck (exit 22)
curl --fail --location --silent --show-error 'https://gpas.latest.testnets.gno.land/?path=gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/pricecheck/v1'
# L6-vault-deploy (exit 0)
bash scripts/deploy-onyx.sh gno/r/spikes/vault imara-dev
# L3-pricecheck-meta-retry (exit 0)
gnokey query vm/qpkgmeta_json -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/pricecheck/v1 -remote https://rpc.onyx.testnets.gno.land:443
# L5-pool-manager (exit 0)
gnokey query vm/qfile -data gno.land/r/gnoswap/pool/v1/manager.gno -remote https://rpc.onyx.testnets.gno.land:443
# L3-pricecheck-render-live (exit 0)
gnokey query vm/qrender -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/pricecheck/v1: -remote https://rpc.onyx.testnets.gno.land:443
# L4-token-meta (exit 0)
gnokey query vm/qpkgmeta_json -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/token/v1 -remote https://rpc.onyx.testnets.gno.land:443
# L4-registry-check (exit 0)
gnokey query vm/qrender -data gno.land/r/nt/grc20reg/v0:gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/token/v1.ISD -remote https://rpc.onyx.testnets.gno.land:443
# L3-pricecheck-probe (exit 0)
gnokey maketx call -insecure-password-stdin -pkgpath gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/pricecheck/v1 -func Probe -gas-fee 100000ugnot -gas-wanted 20000000 -max-deposit 10000000ugnot -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev
# L6-vault-meta (exit 0)
gnokey query vm/qpkgmeta_json -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/vault/v1 -remote https://rpc.onyx.testnets.gno.land:443
# L6-vault-meta-retry (exit 0)
gnokey query vm/qpkgmeta_json -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/vault/v1 -remote https://rpc.onyx.testnets.gno.land:443
# L4-token-mint (exit 0)
gnokey maketx call -insecure-password-stdin -pkgpath gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/token/v1 -func MintOne -gas-fee 100000ugnot -gas-wanted 20000000 -max-deposit 10000000ugnot -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev
# L5-wugnot-registry (exit 0)
gnokey query vm/qrender -data gno.land/r/nt/grc20reg/v0:gno.land/r/gnoland/wugnot.wugnot -remote https://rpc.onyx.testnets.gno.land:443
# L1-hello-block (exit 0)
curl --fail --location --silent --show-error 'https://rpc.onyx.testnets.gno.land:443/block?height=1708286'
# L7-block-start (exit 0)
curl --fail --location --silent --show-error 'https://rpc.onyx.testnets.gno.land:443/block?height=1708304'
# L4-token-balance (exit 0)
gnokey query vm/qeval -data 'gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/token/v1.BalanceOf(address("g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh"))' -remote https://rpc.onyx.testnets.gno.land:443
# L6-vault-deposit (exit 0)
gnokey maketx call -insecure-password-stdin -pkgpath gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/vault/v1 -func Deposit -send 1000000ugnot -gas-fee 100000ugnot -gas-wanted 20000000 -max-deposit 10000000ugnot -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev
# L4-token-id (exit 0)
gnokey query vm/qeval -data 'gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/token/v1.TokenID()' -remote https://rpc.onyx.testnets.gno.land:443
# L0-git-init (exit 0)
git init
# L6-vault-after-deposit (exit 0)
gnokey query vm/qrender -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/vault/v1: -remote https://rpc.onyx.testnets.gno.land:443
# L6-vault-msgrun-refused (exit 1)
gnokey maketx run -insecure-password-stdin -send 1000000ugnot -max-send 1000000ugnot -gas-fee 100000ugnot -gas-wanted 20000000 -max-deposit 10000000ugnot -simulate skip -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev scripts/spikes/vault-run.gno
# L4-registry-after-mint (exit 0)
gnokey query vm/qrender -data gno.land/r/nt/grc20reg/v0:gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/token/v1.ISD -remote https://rpc.onyx.testnets.gno.land:443
# L4-token-storage (exit 0)
gnokey query vm/qstorage -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/token/v1 -remote https://rpc.onyx.testnets.gno.land:443
# L3-pricecheck-storage (exit 0)
gnokey query vm/qstorage -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/pricecheck/v1 -remote https://rpc.onyx.testnets.gno.land:443
# L6-vault-after-msgrun (exit 0)
gnokey query vm/qrender -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/vault/v1: -remote https://rpc.onyx.testnets.gno.land:443
# L6-vault-withdraw (exit 0)
gnokey maketx call -insecure-password-stdin -pkgpath gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/vault/v1 -func Withdraw -gas-fee 100000ugnot -gas-wanted 20000000 -max-deposit 10000000ugnot -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev
# L6-run-submitters (exit 0)
gnokey query params/vm:p:run_submitters -remote https://rpc.onyx.testnets.gno.land:443
# Lall-tests (exit 0)
gno test -v ./gno/...
# Lall-lint (exit 0)
gno lint ./gno/...
# L6-vault-empty (exit 0)
gnokey query vm/qrender -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/vault/v1: -remote https://rpc.onyx.testnets.gno.land:443
# L0-final-balance (exit 0)
gnokey query bank/balances/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh -remote https://rpc.onyx.testnets.gno.land:443
# L6-vault-storage (exit 0)
gnokey query vm/qstorage -data gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/vault/v1 -remote https://rpc.onyx.testnets.gno.land:443
# L7-height-end (exit 0)
gnokey query vm/qeval -data 'gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/hello/v1.Height()' -remote https://rpc.onyx.testnets.gno.land:443
# L7-block-end (exit 0)
curl --fail --location --silent --show-error 'https://rpc.onyx.testnets.gno.land:443/block?height=1708463'
```

Expanded successful addpkg commands (after their target gno test passed):

```sh
# L1-hello-deploy-retry
gnokey maketx addpkg -insecure-password-stdin -pkgpath gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/hello/v1 -pkgdir ./gno/r/spikes/hello -gas-fee 10000000ugnot -gas-wanted 200000000 -max-deposit 100000000ugnot -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev
# L2-mathx-deploy
gnokey maketx addpkg -insecure-password-stdin -pkgpath gno.land/p/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/mathx/v1 -pkgdir ./gno/p/imara/mathx -gas-fee 10000000ugnot -gas-wanted 200000000 -max-deposit 100000000ugnot -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev
# L3-pricecheck-deploy
gnokey maketx addpkg -insecure-password-stdin -pkgpath gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/pricecheck/v1 -pkgdir ./gno/r/spikes/pricecheck -gas-fee 10000000ugnot -gas-wanted 200000000 -max-deposit 100000000ugnot -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev
# L4-token-deploy
gnokey maketx addpkg -insecure-password-stdin -pkgpath gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/token/v1 -pkgdir ./gno/r/spikes/token -gas-fee 10000000ugnot -gas-wanted 200000000 -max-deposit 100000000ugnot -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev
# L6-vault-deploy
gnokey maketx addpkg -insecure-password-stdin -pkgpath gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/spikes/vault/v1 -pkgdir ./gno/r/spikes/vault -gas-fee 10000000ugnot -gas-wanted 200000000 -max-deposit 100000000ugnot -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev
```

### Final summary

| Spike | Result | Implication for Imara |
|---|---|---|
| L0 Toolchain/key/address | PASS | v1.8.1 installed; funded Onyx key and explicit dependency configuration ready. |
| L1 Deploy timing | PASS | Activation queue is real; hello observed unavailable at ~25 s and live by ~46 s. Deploy early and track status. |
| L2 mathx | PASS | 8 math tests pass; 128-bit arithmetic works live. Math package storage deposit 1.2831 GNOT. |
| L3 Clarion | PASS integration; FAIL live feed | Cross-realm read works; GNOT/USD has no feed/quorum, so live price-dependent protocol actions would be frozen. |
| L4 GRC20/registry | PASS | Private ledger minting and realmPath.symbol registry key confirmed on-chain. |
| L5 GnoSwap discovery | PASS | All five paths exist; creation fee 100 GNS; deployer has 0 GNS. No pool created. |
| L6 GNOT custody | PASS in/out and chain refusal; guard coverage limited | 1 GNOT round trip works; MsgRun is blocked upstream by Onyx's allowlist. Vault guard checked locally only. |
| L7 Block time | PASS | Observed 159 blocks in 607.576088577 s, about 3.8212 s/block; use heights for staleness. |

Full validation: 11 passing tests and clean lint. The live protocol remains unbuilt. No Clarion prices submitted and no GnoSwap pool created.
