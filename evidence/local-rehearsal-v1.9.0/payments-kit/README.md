# Payments kit and tip jar on a local v1.9.0 node (2026-12-17)

**Local-node numbers, not on-chain receipts.** Every transaction went to a
single-validator node on 127.0.0.1, chain ID `rehearsal-local`, built from
gnolang/gno tag v1.9.0 (the build mainnet `gnoland-1` runs). It uses the
same genesis as `../` (mainnet's storage price 100 ugnot per byte, gas price
1 ugnot per 1,000 gas, `code_submission_policy` inert), with the local
`test1` key as the package approver in place of GPAS. Throwaway keys only;
no mainnet or Onyx transaction was made.

Packages: `gno/p/imara/payments` as it is, and `gno/r/imara/tipjar` staged
with `scripts/mainnet/stage-deploy.py` (drops the local `[[replace]]`), with
imara-dev's address swapped for the throwaway deployer
`g1qps2e6s4agnr8jhr56u3t7pmjzes8mnyy97uuh` (same length, so gas and stored
bytes carry over). The deployer started with 20 GNOT.

| Step | Signer | OK | Gas wanted | Gas used | Fee (ugnot) | Storage (bytes) | Charged to deployer (ugnot) |
|---|---|---|---|---|---|---|---|
| 01 submit payments kit | deployer | yes | 24,000,000 | 20,132,213 | 30,000 | | 30,000 |
| 02 enable payments kit | approver | yes | 20,000,000 | 10,526,772 | 25,000 | 8,213 | 821,300 |
| 03 submit tip jar | deployer | yes | 29,000,000 | 23,886,926 | 36,250 | | 36,250 |
| 04 enable tip jar | approver | yes | 20,000,000 | 16,012,897 | 25,000 | 21,656 | 2,165,600 |

The deployer went from 20,000,000 to 16,946,850 ugnot: **3.05315 GNOT** in
all (0.06625 GNOT fees, 2.9869 GNOT storage). The enabling fee is paid by
the approver (GPAS on mainnet), the storage by the deployer.

After enabling, the tip jar's `Owner()` is the deployer, not the approver,
so on mainnet it will be imara-dev. Raw output is in `logs/`.

`gno test` for these two packages could not resolve `gno.land/p/nt/grc20/v0`
in this sandbox (the same happens for the protocol package, so it is the
sandbox's module lookup, not the code). The local node type-checks a package
when it enables it, and both were enabled. The kit's 26 Gno tests (14 kit, 12 tip jar) are
recorded as passing in `evidence/payments/README.md`.
