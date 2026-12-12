# Local-node rehearsal of the mainnet deploy (2026-12-12)

**These are local-node numbers, not on-chain receipts.** Every transaction here
went to a single-validator gno.land node on 127.0.0.1, chain ID
`rehearsal-local`. No mainnet or Onyx transaction was made and no real key was
used. This rehearsal was run because the Onyx package checker has been
degraded since 2026-12-12 05:11 UTC and the Onyx rehearsal oracle is still
inert (see `evidence/gpas/status-summary.json`).

## What the node runs

- gno.land **v1.8.1**, commit `296f29ac3a70e2110bdc84c0975aa43625b31132`
  (the version recorded for mainnet in `briefing/TOOLCHAIN.md` and
  `briefing/MAINNET.md`), built from source: `node.txt`.
- Genesis params (`genesis-params.json`) equal mainnet's recorded genesis
  scalars (`evidence/mainnet/genesis-summary.json`): storage price
  **100 ugnot/byte**, default deposit, read/write depth pins,
  `iter_next_cost_flat` 1000, `preprocess_gas_per_byte` 1250, initial gas
  price 1 ugnot per 1000 gas, empty `restricted_denoms` (as the live mainnet
  param), and **`code_submission_policy = "inert"`** with an empty
  `inert_submission_charge`.
- Differences from mainnet: one local key (`rh-approver`) is the package
  approver, so activation happens at once instead of waiting for GPAS; local
  fee and storage collectors; no CLA realm activity; one validator.

## What was deployed

Copies of `gno/p/imara/mathx`, `gno/r/imara/oracle` and `gno/r/imara/mainnet`
with only these substitutions, all the same length (40-character bech32), so
byte counts and storage are unchanged:

| Mainnet address | Local test key |
|---|---|
| deployer `g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh` | `rh-dev` `g1hgucl92cgrnsxvl7vx3kt6lzuntrtlmuaypx0v` |
| attester 1 `g1nvjgkpzak2kuc732zehp9zs9jczc288q9lprur` | `rh-att1` `g13uqhzsjrmqpmdpgl7v3jv9v2uxut5n3ce5kejd` |
| attester 2 `g1wtew5qxgqzt99qspldctzlk4y8mkmzv9dla677` | `rh-att2` `g1qv6f0y8uph7j5a0ckqm0kkjrwlrqzeuyys6q4g` |
| attester 3 `g16zdeexk6qhtc5vp9vuwh5sjyx6nlw8l7ckgal5` | `rh-att3` `g1ezvsryuyks9pcvu0rjfprd8thwtrzcct8a73u9` |

Source sizes were checked equal before and after (mathx 7,019 B, oracle
10,355 B, protocol 99,188 B). The keys are throwaway keys in a keybase outside
the repository.

Prices posted are **local test inputs** (8 decimals) modelled on the last
recorded market median in this repo's evidence ($0.0436): 4,358,165,
4,357,900 and 4,358,400, then 4,100,000, 4,099,800 and 4,100,300 to push one
trove under 150%. They are not live quotes.

## Findings that change the mainnet plan

1. **The protocol as committed is refused.** `gno/r/imara/mainnet/gnomod.toml`
   keeps a `[[replace]]` pointing at `../oracle` for local tests. v1.8.1
   refuses it on submit: `development packages are not allowed`
   (`logs/05-addpkg-protocol-as-committed.log`). The runbook's protocol
   command would have failed on mainnet, and so would the Onyx rehearsal
   protocol (built the same way). Fix: `scripts/mainnet/stage-deploy.py`
   copies the package with the replace removed (no other byte changes);
   `scripts/deploy-onyx.sh` now uploads that staged copy whenever the
   package has a replace. The staged protocol deployed and activated.
2. **OpenTrove needs more than the planned 1 GNOT storage cap.** It stores
   10,165 bytes (1.0165 GNOT). With `-max-deposit 1000000ugnot` it is refused
   in simulation (`logs/failed-1gnot-cap-11-open-trove.log`; the later steps
   in that first try failed only because no trove existed). With 2 GNOT it
   passes. `scripts/mainnet/rehearse.py` now uses 2 GNOT for calls.
3. **Under the inert policy the creator pays storage at activation**, not at
   submit. The submit charges only the gas fee (and preprocess gas, which is
   why the protocol submit uses about 129M gas). imara-dev must still hold
   enough GNOT when the approver enables each package, or the enable fails and
   the package stays parked.

## Measured table

See `TABLE.md` (all steps, including refused ones) and `receipts.jsonl`
(machine-readable, with balances before/after). Summary of what imara-dev
would pay to deploy:

| Package | Submit gas used / wanted | Submit fee | Activation storage | Storage charged to creator | Activation gas (paid by approver) |
|---|---:|---:|---:|---:|---:|
| mathx/v1 | 11,380,901 / 20,000,000 | 0.025 GNOT | 12,831 B | 1.283100 GNOT | 5,430,362 |
| oracle/v1 | 15,644,906 / 20,000,000 | 0.025 GNOT | 11,504 B | 1.150400 GNOT | 5,811,669 |
| v2 protocol (staged) | 128,958,916 / 200,000,000 | 0.250 GNOT | 127,180 B | 12.718000 GNOT | 35,154,089 |
| **Total** | | **0.300 GNOT** | **151,515 B** | **15.151500 GNOT** | |

Deploy total **15.4515 GNOT**; with 30% buffer **20.09 GNOT**. The mathx
storage (12,831 B) equals the historical Onyx measurement exactly. Of the
protocol's 127,180 activation bytes, 124,918 stay in the realm and the rest
lands in other realms touched by init (token registry).

Protocol calls (30M gas wanted, 0.0375 GNOT fee each):

| Call | Gas used | Storage change | Net to signer besides the coins moved |
|---|---:|---:|---|
| OpenTrove 2 IMD, 100 GNOT | 14,768,655 | +10,165 B | 1.0165 GNOT storage + fee |
| AddColl 1 GNOT | 10,211,037 | 0 | fee |
| DepositSP 0.5 IMD | 11,503,874 | +4,095 B | 0.4095 GNOT + fee |
| DepositSavings 0.5 IMD | 11,145,312 | +1,053 B | 0.1053 GNOT + fee |
| WithdrawSavings (all 495,049 shares) | 11,132,531 | −1,035 B | 0.1035 GNOT refunded |
| Redeem 0.01 IMD, max fee 1% | 18,425,274 | +1,445 B | 0.1445 GNOT + fee |
| OpenTrove 2.3 IMD, 100 GNOT (second borrower) | 16,791,602 | +10,059 B | 1.0059 GNOT + fee |
| Liquidate (SP absorbs 0.5 IMD, rest redistributed) | 21,796,486 | −7,947 B | liquidator got 0.7947 GNOT refund + 0.5 GNOT bonus |
| ClaimSPGains | 9,367,678 | −2,016 B | 0.2016 GNOT refunded |

Oracle posts (20M gas wanted, 0.025 GNOT fee each): first posts 2,455,761 to
2,456,771 gas and 17 + 2 + 2 = **21 bytes** in total (matches the golden
storage filetest); overwrites 2,147,865 to 2,148,515 gas and **0 bytes**
(oracle realm storage 11,525 B before and after). All calls stayed far below
their gas caps.

End state (`final-state.txt`): one trove with 182.575366 GNOT and 4.8115 IMD
debt after redistribution; supply 4.8115 IMD; native custody bank = assigned,
dust 0; oracle 4,100,000 with 3 fresh samples.

## Reproduce

`scripts/local-rehearsal/run-all.sh` lists every command in order, using
`run_step.py` (records one local transaction; refuses any non-local remote)
and `qeval.py` (local read-only queries). Raw output for every step is in
`logs/`. `protocol-staging-digests.json` has the SHA-256 of each staged
protocol file.
