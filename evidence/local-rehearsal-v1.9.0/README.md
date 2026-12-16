# Local-node rehearsal on gno.land v1.9.0 (2026-12-16)

**Local-node numbers, not on-chain receipts.** Every transaction went to a
single-validator node on 127.0.0.1, chain ID `rehearsal-local`, with throwaway
keys. No mainnet or Onyx transaction was made and no real key was used.

Rerun because mainnet `gnoland-1` reported build **v1.9.0** on 2026-12-16
(the 2026-12-12 rehearsal in `../local-rehearsal/` used v1.8.1). Node and
version: `node.txt`. Genesis VM and auth params: `genesis-params.json`
(mainnet's values for storage price 100 ugnot/byte, gas price 1 ugnot per
1,000 gas, `preprocess_gas_per_byte` 1250, `code_submission_policy` inert,
empty inert charge; one local key, `rh-approver`, enables packages instead of
GPAS). The deployer `rh-dev` started with exactly 100 GNOT, like imara-dev.

Packages: copies of `gno/p/imara/mathx`, `gno/r/imara/oracle` and the staged
`gno/r/imara/mainnet` with the deployer and attester addresses swapped for
local keys of the same length (`rh-dev` `g1h7qezr7f5arxw27sg2g0vpzs3kv4av004nxumm`,
`rh-att1..3` `g1ljp4mqdzr3maqn62tzf999caaz9athz2ss0r73`,
`g15k9p8qmtma0e2lpw7f9puwd8tcwrj36s4f2qaa`,
`g1cgdzapszd0dp0ucdghe5eufmrccca4jpmq4axd`). Prices posted are local test
inputs, not quotes. Steps, gas and charges: `TABLE.md`; one JSON line per
step: `receipts.jsonl`; raw output: `logs/`.

## Findings used in `briefing/MAINNET_LAUNCH.md`

1. Costs match v1.8.1: deploy gas 11,380,808 / 15,644,813 / 128,958,806 and
   storage 12,831 / 11,504 / 127,180 bytes. With the tighter caps (14M, 19M,
   155M gas; fees at 1.25 ugnot per 1,000 gas; 1.7, 1.5 and 16 GNOT storage
   caps) the deploy cost the deployer **15.3865 GNOT** (0.235 fees + 15.1515
   storage), against 15.4515 with the old caps.
2. The protocol's submission succeeds while mathx and oracle are inert, but
   enabling it fails (`undefined: mathx`) until both are enabled
   (`logs/04-enable-protocol-before-deps.log`). Nothing was charged.
3. The `-max-deposit` given at submission is enforced at activation: a mathx
   copy submitted with a 1 GNOT cap could not be enabled (`requires
   1283100ugnot for 12831 bytes`, `side-checks/storage-cap-below-cost*`).
   On mainnet that would mean a new paid submission, so caps keep a margin.
4. Test files are not charged storage: copies of all three packages without
   `*_test.gno` files stored exactly the same bytes when enabled
   (`side-checks/without-test-files.jsonl`).
5. A send with 1,000,000 gas fails in simulation (it needs 1,237,876) and
   costs nothing (steps 08 to 10). Sends use 1,500,000 gas.
6. Oracle posts fit 3,000,000 gas and 0.00375 GNOT: first posts used up to
   2,457,121 gas and stored 17 bytes (first ever) or 2 bytes; repeat posts
   used about 2,148,500 gas and stored nothing.
7. A 2 IMD trove opened against the posted price (14,770,671 gas, 10,165
   bytes), so the oracle-to-protocol path works on v1.9.0.
