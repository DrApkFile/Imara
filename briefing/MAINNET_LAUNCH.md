# Mainnet launch sheet (gnoland-1, v1.9.0)

This is the exact list of mainnet transactions for launching Imara, in order.
**Nothing here has been broadcast.** Kenephil runs each command on his own
machine with his own keys, one step at a time, after a separate yes for that
step. No private key or mnemonic ever leaves his machine for steps 1 to 6.

Checked 2026-12-16 around 10:50 to 11:10 UTC on `rpc.gno.land`: chain
`gnoland-1`, build **v1.9.0**, gas price 1 ugnot per 1,000 gas, storage price
100 ugnot per byte, `code_submission_policy` **inert**, no inert submission
charge, all three Imara paths **absent**, imara-dev holding **100 GNOT**
(Gnome Tavern gas grant). The mainnet package checker
([GPAS](https://gpas.gno.land/)) is in **automatic** mode: on 2026-12-16 a
passed package was enabled about one hour after its verdict; some packages
were still waiting in its review queue.

## Where the numbers come from

Every fee, gas limit and storage cap below was rehearsed on a local
**v1.9.0** node with mainnet's VM and auth parameters, the inert policy and a
deployer funded with exactly 100 GNOT: `evidence/local-rehearsal-v1.9.0/`.
The local packages differ from the mainnet ones only by same-length addresses,
so gas and stored bytes carry over. Findings that shaped this sheet:

- Gas used: mathx 11,380,808; oracle 15,644,813; protocol 128,958,806. Each
  gas limit below is about 20% above that, and each fee is the gas limit times
  1.25 ugnot per 1,000 gas (25% above today's price, in case it rises).
- Storage taken from imara-dev **when each package is enabled**: mathx 12,831
  bytes (1.2831 GNOT), oracle 11,504 bytes (1.1504 GNOT), protocol 127,180
  bytes (12.718 GNOT). Same as the v1.8.1 run on 2026-12-12.
- The `-max-deposit` given at submission is enforced at **activation**. With a
  cap below the real storage, activation fails, and the only fix would be a new
  paid submission at a new path (`evidence/local-rehearsal-v1.9.0/README.md`).
  So the caps keep a 25 to 32% margin. A cap is a ceiling, not a charge: only
  the measured storage is taken.
- Test files cost no storage: copies without `*_test.gno` stored the same
  bytes. The packages are uploaded as they are.
- The protocol can be submitted while mathx and oracle are still inert, but
  enabling it fails until both are live. **Submit the protocol only after both
  are live**, so the checker never sees it before its imports exist.
- A transaction with too little gas fails in simulation and costs nothing
  (seen with a 1,000,000-gas send). `gnokey` simulates before broadcasting by
  default, so a bad command stops before it is paid for. Every step below also
  has a free dry run (`-simulate only`).

## Expected spend from imara-dev's 100 GNOT

| Step | Gas fee | Storage at activation | Sent | Expected | Most it can cost |
|---|---|---|---|---|---|
| 1 Submit mathx | 0.0175 | 1.2831 | | 1.3006 | 1.7175 |
| 2 Submit oracle | 0.02375 | 1.1504 | | 1.17415 | 1.52375 |
| 3 Submit protocol | 0.19375 | 12.718 | | 12.91175 | 16.19375 |
| 4 to 6 Fund three attesters | 3 × 0.001875 | | 3 × 1.5 | 4.505625 | 4.505625 |
| **Total** | **0.240625** | **15.1515** | **4.5** | **19.892125** | **23.940625** |

imara-dev is expected to keep about **80.1 GNOT** (at least 76.06 GNOT in the
worst case). The 4.5 GNOT sent to the attesters pays for oracle posts at
0.00375 GNOT each (plus 0.0017 GNOT once for the first post of attester 1 and
0.0002 for each of the others), enough for about 400 posts per attester,
which covers a post at every 20-minute run until 2026-12-22 00:00 UTC
(about 380). Attesters only post when their last price is 450 blocks old
(about 29 minutes) or the market moved 0.5%, so expect roughly half that.
Anything left stays in the team's own attester keys.

Not in this budget, and not affordable with these funds: a GnoSwap IMD pool
(step 9) and a team trove (2 IMD is the
smallest loan, 2.51 IMD of debt with the reserve; the minimum collateral
ratio is 150%, so at about $0.0435 per GNOT it needs at least 87 GNOT, and
the 100 GNOT rehearsal trove sat at 173%, liquidated after a 13% price drop).

## Before step 1 (read-only, free)

```sh
cd Imara && git pull
git log -1 --format=%H            # the commit this sheet was checked at, or later
gnokey list                       # imara-dev must show g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh
gnokey query bank/balances/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh -remote https://rpc.gno.land:443
gnokey maketx addpkg -h 2>&1 | grep -c simulate   # 1 or more: this gnokey simulates first
python3 scripts/mainnet/tree-digest.py gno/p/imara/mathx gno/r/imara/oracle
```

Expected balance `100000000ugnot`. Expected digests (stop if either differs;
on Windows, a checkout with CRLF line endings will differ and must not be
uploaded):

```
5afd1fa1f178a8154cc7851556f0073ac84edeb02b7d49d03dd69a1343d56ead  3 files  gno/p/imara/mathx
2e702eddc91326a220e498467fae9a387a51ae2bd9200c51f926f67f9e35cb0f  7 files  gno/r/imara/oracle
```

To check a package's state at any time (free):

```sh
gnokey query vm/qpkgmeta_json -data <package path> -remote https://rpc.gno.land:443
```

`"status":"absent"` means nothing is there, `"inert"` means submitted and
waiting for GPAS, `"live"` means enabled. The checker's view of a path is at
`https://gpas.gno.land/?path=<package path>`.

## Progress on `gnoland-1`

Recorded in [`evidence/mainnet-deploy/`](../evidence/mainnet-deploy/README.md).

| Step | Done | Result |
|---|---|---|
| 1 mathx | 2026-12-16 ~11:48 UTC, height 2325117, tx `eiasWLx/IFdYEZuheKhaVnP+PRpHjx+2W1s36GuxPU8=` | live at 12:49 UTC; imara-dev 99.9825 GNOT after submit, as expected |
| 2 oracle | 2026-12-16 ~12:01 UTC, height 2325314, tx `AGzh/OBivP/rThM0V7VR+N83nGw63GwJBk3QFsmEogU=` | live at 13:03 UTC; imara-dev 97.52525 GNOT with both deposits taken, as expected |
| 3 protocol | 2026-12-16 ~13:21 UTC, height 2326545, tx `Qxtmw9qq0p7a+3vZLIKXZAuEIYD1doWriejBzPEd9Vg=` | live at 14:22 UTC; deposit 12.7197 GNOT; imara-dev 80.106175 GNOT |
| 4 to 6 attesters | 2026-12-16 ~13:27-13:29 UTC, heights 2326616, 2326620, 2326658 | each attester holds 1.5 GNOT; imara-dev 92.825875 GNOT as expected |
| 7 first prices | 2026-12-16 18:29 UTC, Actions run 49872237381 | all 3 attesters fresh, GNOT/USD 4217209 (8 decimals); protocol unfrozen |
| 8 scheduled prices | 2026-12-16 22:48 UTC, Actions run 49924547409 started by the Cloudflare trigger | all 3 attesters fresh, GNOT/USD 4034216 (8 decimals); trigger runs at :07, :27, :47 until 2026-12-22 00:00 UTC |
| 10 attester top-ups | 2026-12-17 ~09:17 UTC, heights 2344837, 2344840, 2344843, tx `yEZJR9YwO/hRF2758oxhysgauIBsTDseWQzF7YEU3Rg=`, `ClJV+Gg0Rl3FxyK7siYWY8eZtg9l8UWIalb+FE7uwSU=`, `mNyh1yTYK1GS+O4rhLvMpj1e5sJLwmzVdz3JgBDcpNc=` | 1 GNOT each (gas used 934,745); attester 3 read 2.42105 GNOT after |
| 11 payments kit | 2026-12-17 ~09:17 UTC, height 2344845, tx `rPx/oW9S9wHO7+NFg7M9B8jchpB2DuHdEBCs0ug1Bno=`, gas used 20,144,155 | checker passed it at 09:17:34 UTC; read `live` at 10:19 UTC; storage charge 0.8213 GNOT, as rehearsed; imara-dev 76.24925 GNOT |
| 12 tip jar | 2026-12-17 ~11:51 UTC, height 2347200, tx `fL8B9Tp8DFLTpyfc4q6ISzKQmLd8aZQyIqG2ZcD/Hvk=`, gas used 23,897,780 | checker passed it at 11:51:16 UTC; read `live` at 12:53 UTC, owner imara-dev; storage about 2.1657 GNOT; imara-dev 74.0474 GNOT |

## Step 1: submit mathx

Dry run (free, signs nothing that is broadcast). Expect `GAS USED:` about
11,380,8xx and no error:

```sh
gnokey maketx addpkg -pkgpath gno.land/p/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/mathx/v1 -pkgdir ./gno/p/imara/mathx -gas-fee 17500ugnot -gas-wanted 14000000 -max-deposit 1700000ugnot -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast -simulate only imara-dev
```

Broadcast (needs a yes): same command without `-simulate only`.

```sh
gnokey maketx addpkg -pkgpath gno.land/p/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/mathx/v1 -pkgdir ./gno/p/imara/mathx -gas-fee 17500ugnot -gas-wanted 14000000 -max-deposit 1700000ugnot -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast imara-dev
```

Costs 0.0175 GNOT now; 1.2831 GNOT more when GPAS enables it (cap 1.7).
Check: output ends with `OK!` and a `TX HASH`; the metadata query shows
`"status":"inert"` and `"max_deposit":"1700000ugnot"`; balance
`99982500ugnot`. Search the TX HASH on gnoscan.io with Mainnet selected.

## Step 2: submit oracle

Can go straight after step 1 (the oracle imports nothing of ours). Dry run,
expect `GAS USED:` about 15,644,8xx:

```sh
gnokey maketx addpkg -pkgpath gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/oracle/v1 -pkgdir ./gno/r/imara/oracle -gas-fee 23750ugnot -gas-wanted 19000000 -max-deposit 1500000ugnot -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast -simulate only imara-dev
```

Broadcast (needs a yes):

```sh
gnokey maketx addpkg -pkgpath gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/oracle/v1 -pkgdir ./gno/r/imara/oracle -gas-fee 23750ugnot -gas-wanted 19000000 -max-deposit 1500000ugnot -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast imara-dev
```

Costs 0.02375 GNOT now; 1.1504 GNOT more at activation (cap 1.5). Check as in
step 1; balance `99958750ugnot` until GPAS enables either package.

**Then wait** until both paths show `"status":"live"` (expected about an
hour after the GPAS verdict; ask on the gno.land Discord if either is still
waiting after 2 hours, using `briefing/GPAS_DISCORD_DRAFT.md`). After both
are live, imara-dev should hold `97525250ugnot`.

## Step 3: submit the protocol (only after mathx and oracle are live)

The committed protocol keeps a `[[replace]]` for local tests, which the chain
refuses, so upload a staged copy:

```sh
python3 scripts/mainnet/stage-deploy.py ./gno/r/imara/mainnet ./build/deploy/mainnet
python3 scripts/mainnet/tree-digest.py ./build/deploy/mainnet
```

Expected digest:

```
63cff4fbdc5ad25f5f86ff269989e43aa11b866a271088d927e27c35b54560ef  28 files  ./build/deploy/mainnet
```

Dry run, expect `GAS USED:` about 128,958,8xx:

```sh
gnokey maketx addpkg -pkgpath gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2 -pkgdir ./build/deploy/mainnet -gas-fee 193750ugnot -gas-wanted 155000000 -max-deposit 16000000ugnot -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast -simulate only imara-dev
```

Broadcast (needs a yes):

```sh
gnokey maketx addpkg -pkgpath gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2 -pkgdir ./build/deploy/mainnet -gas-fee 193750ugnot -gas-wanted 155000000 -max-deposit 16000000ugnot -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast imara-dev
```

Costs 0.19375 GNOT now; 12.718 GNOT more at activation (cap 16). Once live:
`https://gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2` shows
"Mainnet. Unaudited.", zero troves and "price unavailable" until the
attesters post. Expected balance once live: `84613500ugnot`.

## Steps 4 to 6: fund the three mainnet attesters

Can run any time after step 2 is live (the oracle must exist for posts to be
useful). Each send: dry run first (expect `GAS USED:` about 1,237,8xx), then
broadcast with a yes. 1.5 GNOT each.

```sh
gnokey maketx send -to g1nvjgkpzak2kuc732zehp9zs9jczc288q9lprur -send 1500000ugnot -gas-fee 1875ugnot -gas-wanted 1500000 -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast imara-dev
gnokey maketx send -to g1wtew5qxgqzt99qspldctzlk4y8mkmzv9dla677 -send 1500000ugnot -gas-fee 1875ugnot -gas-wanted 1500000 -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast imara-dev
gnokey maketx send -to g16zdeexk6qhtc5vp9vuwh5sjyx6nlw8l7ckgal5 -send 1500000ugnot -gas-fee 1875ugnot -gas-wanted 1500000 -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast imara-dev
```

Each costs 1.501875 GNOT. Check each attester's balance shows
`1500000ugnot`. Expected imara-dev balance after all three: `80107875ugnot`.

## Step 7: first oracle prices

Each post: 3,000,000 gas, 0.00375 GNOT fee, 0.01 GNOT storage cap (gas used
2,456,111 to 2,457,121 for a first post and about 2,148,500 for later ones;
storage 17 bytes for the first post ever, 2 bytes for each other first post).
The price comes from live market quotes, never typed by hand:

```sh
python3 scripts/attester/mainnet_plan.py
```

It refuses to suggest posts until all three paths are live, checks the
oracle's attester list on chain, fetches CoinGecko, CoinMarketCap and Kraken
quotes, and prints one exact `gnokey maketx call ... Submit` command per
attester that is due, with its digest. Each printed command expires after two
minutes; run the planner again for a fresh one. Either:

- run the three printed commands from the attester keybase on Kenephil's
  machine (`-home ~/.config/imara-mainnet/keybase`), each with its own yes; or
- turn on the automatic mainnet attester job (step 8), which posts from
  GitHub Actions within the same caps.

## Step 8: automatic attester posts (separate yes, off by default)

**Cutoff moved, 2026-12-18.** Results now come by December 24, so automatic posting on
mainnet and Onyx Live stops at **2026-12-26 00:00 UTC** instead of December 22
(`scripts/attester/schedule.py`, both Cloudflare workers). The December 22 figures
below are the original plan. Demo was moved to December 26 the same evening.

Ready and off; see `briefing/MAINNET_AUTOMATION.md`. The workflow's `sign`
job posts from GitHub Actions with the three attester keys already stored as
repository secrets: only `Submit` on the Imara oracle, at 3,000,000 gas and
0.00375 GNOT per post, simulated first, only when a sample is 450 blocks old or
the market moved 0.5%, stopping at 2026-12-22 00:00 UTC, and never with
imara-dev or the Onyx keys. Rehearsed on the local v1.9.0 node
(`evidence/local-rehearsal-v1.9.0/signer/`): 3,750 ugnot per post, about
0.9 GNOT per signer to 22 December, never more than the 1.5 GNOT each holds.

To switch it on, after step 7 and with your own yes: set the repository
variables `IMARA_MAINNET_ATTESTERS_ENABLED` and `IMARA_MAINNET_SIGNING` to
`true`. Until then, posts are made by hand as in step 7.

## Step 9 (optional): IMD / GNOT pool on GnoSwap. Does not fit 100 GNOT

The pool stays on Onyx for judging: the Live IMD/wugnot pool created there on
2026-12-13 (`evidence/gnoswap/README.md`, 1 IMD plus about 25.9 GNOT) was read
again on 2026-12-16 about 11:20 UTC and position #31 is still active with
liquidity 5093681. Nothing below has been done on mainnet, and nothing in the
README or JUDGING.md claims a mainnet pool.

Read 2026-12-16 about 11:45 UTC: GnoSwap's mainnet pool creation fee is still
**100 GNS** (`gno.land/r/gnoswap/pool.GetPoolCreationFee()` = 100000000), and
GNOT was $0.0428 on CoinGecko. The pool needs IMD, and the only way to get IMD
is to borrow it from Imara, so it needs a trove first:

| Part | GNOT | Spent or locked |
|---|---|---|
| Deploy and attesters (steps 1 to 6) | 19.9 | spent, apart from the 4.5 sent to the attesters |
| Smallest trove: borrow 2 IMD (2.51 IMD debt) at the 150% minimum ratio | 88 at the floor, about 110 for a safe 190% | locked, returned when the 2.51 IMD is repaid |
| Buy 100 GNS for the creation fee (quote on 2026-12-13: 24.59 GNOT) | about 25 | spent |
| Pool liquidity: 1 IMD and about 23.4 GNOT of wrapped GNOT at $1 per IMD | about 23.4 | locked in the position, withdrawable |
| Gas and storage for the nine pool transactions | under 7.62 (caps) | spent |

That is about **160 to 185 GNOT** against the 100 GNOT grant. A smaller pool
(for example 0.1 IMD with about 2.3 GNOT) saves about 21 GNOT, but the trove
and the GNS fee alone still put it over 100. So the pool waits until there is
about 60 to 85 more mainnet GNOT. With that, the order is: steps 1 to 7, open
the trove once the oracle shows a fresh price, then the pool script in
`briefing/LAUNCH_DAY.md` (`scripts/gnoswap/create-pool-mainnet.sh`: wrap,
approve-swap, swap, approve-fee, create, approve-imd, approve-lp, mint,
clear-router, clear-lp), each step shown in full and confirmed with a typed
yes. The same script made pool position #31 on Onyx
(`evidence/gnoswap/README.md`).

## Step 10: top up the three attesters (1 GNOT each)

Read on 2026-12-17 08:20 UTC: the attesters held 1.42705, 1.42855 and
1.42855 GNOT, about 0.07 GNOT spent each since the first post (about 19
posts). At the most a run can cost, 3 posts an hour at 0.00375 GNOT, each
needs about 1.26 GNOT more to reach 2026-12-22 00:00 UTC, so they would just
make it. One more GNOT each is a buffer, not a fix. Each send: dry run first
by adding `-simulate only`, then broadcast.

```sh
gnokey maketx send -to g1nvjgkpzak2kuc732zehp9zs9jczc288q9lprur -send 1000000ugnot -gas-fee 1875ugnot -gas-wanted 1500000 -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast imara-dev
gnokey maketx send -to g1wtew5qxgqzt99qspldctzlk4y8mkmzv9dla677 -send 1000000ugnot -gas-fee 1875ugnot -gas-wanted 1500000 -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast imara-dev
gnokey maketx send -to g16zdeexk6qhtc5vp9vuwh5sjyx6nlw8l7ckgal5 -send 1000000ugnot -gas-fee 1875ugnot -gas-wanted 1500000 -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast imara-dev
```

Each costs 1.001875 GNOT, 3.005625 GNOT in all.

## Steps 11 and 12: the IMD payments kit and tip jar

Both paths read **absent** on `gnoland-1` on 2026-12-17 08:21 UTC. New
packages only; nothing live changes. Rehearsed on a local v1.9.0 node:
`evidence/local-rehearsal-v1.9.0/payments-kit/`. Gas limits are about 20%
above the gas used and fees are 1.25 ugnot per 1,000 gas; the storage caps
keep about 30% over the measured storage.

| Step | Gas fee | Storage at activation | Expected | Most it can cost |
|---|---|---|---|---|
| 11 Submit payments kit | 0.03 | 0.8213 (8,213 bytes) | 0.8513 | 1.13 |
| 12 Submit tip jar | 0.03625 | 2.1656 (21,656 bytes) | 2.20185 | 2.83625 |
| **Total** | **0.06625** | **2.9869** | **3.05315** | **3.96625** |

Step 11, the payments kit (no local `replace`, uploaded as it is):

```sh
gnokey maketx addpkg -pkgpath gno.land/p/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/payments/v1 -pkgdir ./gno/p/imara/payments -gas-fee 30000ugnot -gas-wanted 24000000 -max-deposit 1100000ugnot -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast imara-dev
```

Step 12, the tip jar, **only after the payments kit reads live** (it
imports the kit). Stage it first to drop the local `[[replace]]`:

```sh
python3 scripts/mainnet/stage-deploy.py gno/r/imara/tipjar build/deploy/tipjar
gnokey maketx addpkg -pkgpath gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/tipjar/v1 -pkgdir ./build/deploy/tipjar -gas-fee 36250ugnot -gas-wanted 29000000 -max-deposit 2800000ugnot -chainid gnoland-1 -remote https://rpc.gno.land:443 -broadcast imara-dev
```

Add `-simulate only` before `imara-dev` for a free dry run of either
(expect `GAS USED:` about 20,132,2xx and 23,886,9xx). After both are enabled,
the tip jar's owner is imara-dev. Expected imara-dev balance after steps 10
to 12: about 74.047 GNOT (at least 73.134).

## After launch

- Site: `https://<site>/?network=mainnet&instance=live` appears once all
  three paths read `live` (the app checks this itself).
- Record each submission and activation height, fee and storage charge in
  `briefing/MAINNET_RUNBOOK.md` under "Observed package approval timing".
