# Current funding — early Onyx attesters

Updated 2026-12-11. This plan supersedes the December 9 plan, retained in
[funding history](attester-start-forward/funding-before.md). All amounts are Onyx
**testnet GNOT**. Existing collateral and Clarion stakes are excluded and untouched.

## Approved windows and budget

- Start at the December 11 approval; initiate no further submissions from
  **2026-12-16 13:00 UTC**. Pause until the fallback window.
- Reduced fallback: **2026-12-17 12:00 UTC to 2026-12-19 00:00 UTC**, covering
  December 17–18. Both ends are enforced by the workflow and bot; stop is exclusive.
- Every 45 minutes, 32 calls/day/key. The bot fetches a fresh market median from
  at least two distinct providers, refuses spread >3%, and never accepts a saved
  or manually entered price. Source freshness remains 300 seconds.
- **Maximum per call: 0.625 GNOT** (0.025 gas + enforced 0.6 storage ceiling).
  **20 GNOT/day/key; 60 total/day.** Actual storage can cost less; no refund or
  future fee decrease is assumed. Below 20 GNOT, funded keys still post/verify
  and the workflow exits nonzero with a runway warning.
- Fund up to **149 primary rounds** (148 UTC cron slots plus the immediate
  first round), **48 fallback rounds**, and **32 reserve rounds**: 229 × 0.625
  = **143.125 GNOT/key**, covering 7.15625 active posting days at the ceiling.
  Unscheduled extra runs consume this reserve. Bank transfer fees are additional.
- Final judging now targets mainnet per the user's update. This budget and
  workflow remain Onyx-only; they authorize no mainnet transaction or deployment.

The actual Clarion parameters were quorum 3 and freshness 900 blocks. At
21:48 UTC, the latest 900 blocks spanned **54m06s**, giving **9m06s** over the
requested cadence. GitHub schedules are best effort and can be delayed; this
measurement does not guarantee continuous freshness through queue/RPC outages.
[Raw freshness sample](attester-start-forward/freshness-before.json).

## Balances shown before starting

[Checked at 21:48 UTC](attester-start-forward/balances-before.json):

| Account | GNOT before transfers | Coverage at maximum daily cost | Funding to attester |
|---|---:|---:|---:|
| imara-dev | 620.000000 | — | source |
| imara-attester-1 | 43.562418 | 2.1781209 days | 99.562582 |
| imara-attester-2 | 43.562418 | 2.1781209 days | 99.562582 |
| imara-attester-3 | 43.360918 | 2.1680459 days | 99.764082 |

The original balances would run out before December 16. The displayed funding
plan transfers **298.889246 GNOT** from dev, with **0.075 GNOT** total fees.
All three targets become 143.125 GNOT. No additional funding is needed for the
approved rounds and reserve at this ceiling.

The user separately requested **100 GNOT** to
`g18m7y7a9kdq08k07pcv9jfa7p8s24jk4ha54yrf`, with **0.025 GNOT** fee.
That transfer was confirmed at block 1791557 with hash
`rCI4uCpDk5A/4+giHZB/tIvqCguzxrCdO/QxyVs4Aj0=`. The first timed-out command and reconciliation
are retained; a retry was made only after confirming no sender debit, recipient
credit or matching pending transaction. [Confirmed result](attester-start-forward/requested-wallet-transfer-attempt2.json).

After that transfer and the three planned top-ups, dev retains **221.010754
GNOT**, above the 20-GNOT minimum reserve. No future faucet claim is counted.

## Displayed top-up commands

Private signing input is supplied only through stdin. Each bank transfer uses
25,000ugnot gas fee and 2,000,000 gas wanted. These commands were displayed
before execution:

```sh
gnokey maketx send -insecure-password-stdin -to g1ad2t233d3gqs063zq0l8ktuvz5yu3ccuz7kjdk -send 99562582ugnot -gas-fee 25000ugnot -gas-wanted 2000000 -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev
gnokey maketx send -insecure-password-stdin -to g10z3eszwh5f6plc36fs4qqadv9e98vxlyx7zgun -send 99562582ugnot -gas-fee 25000ugnot -gas-wanted 2000000 -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev
gnokey maketx send -insecure-password-stdin -to g1ykut7qhdk6v5jf8ze9rn6hp3v8qmdpll8xfz2p -send 99764082ugnot -gas-fee 25000ugnot -gas-wanted 2000000 -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 -broadcast imara-dev
```

Funding plan and raw public results are retained in
[attester-start-forward](attester-start-forward/). First-round quotes,
submission hashes and the Vercel price verification are recorded after the run.

## Confirmed top-ups

| Transfer | GNOT | Block | Transaction |
|---|---:|---:|---|
| dev → attester 1 | 99.562582 | 1791570 | `e76G3PmZgQkgs2pZQfnp4jwTeekwCAZjEpQ8yhHCD4s=` |
| dev → attester 2 | 99.562582 | 1791576 | `3hDMYE65DwPC+yYPKAixb43mhgX+mmOW0peYwswyddk=` |
| dev → attester 3 | 99.764082 | 1791578 | `A5tXpqh+pCmk+OP0sQIBq7Fc1kMFV5kP3ztuhOOTUoE=` |

[Verified after funding](attester-start-forward/balances-after-funding.json):
all three attesters **143.125000 GNOT**, dev **221.010754 GNOT**.
Each target covers **7.15625 active posting days** at the enforced cost ceiling.

## December 12 operating check

[Hosted run 48919529039](https://github.com/DrApkFile/Imara/actions/runs/48919529039)
verified 143.125 GNOT per key, then refused market spread above 3% before
submitting or spending a submission fee. No further funding is required for
the approved budget. The 45-minute workflow is enabled; new scheduled delivery
was not observed during this check, and provider guard refusals/runner delays
prevent any promise of continuous freshness. The first Live-price screenshot is
pending an accepted batch; automatic Vercel verification/artifact capture is armed.
[Latest result](attester-start-forward/latest-result.json).


## December12 revision —30-minute market /20-minute local Demo cadence

The45-minute calculation above is historical. The market workflow now attempts
48 rounds/day/key to preserve15–20 minutes of queue-delay headroom within the
measured900-block freshness window. Maximum cost is30 GNOT/day/key,90 total.
The primary cutoff and36-hour December17–18 fallback are unchanged. Demo3 uses
its approved local systemd user timer every20 minutes: measured1.8 GNOT/day,
maximum2.52/day, with imara-dev kept off CI.

The04:32 UTC bank observation after the first six market posts was142.250900,
142.250900 and142.050000 GNOT. These cover4.741697,4.741697 and4.735 active days
at the new ceiling. Conservatively209 primary rounds from that observation until
December16 13:00 cost130.625 GNOT/key, so none is forecast to run dry before the
primary cutoff. No additional transfer was made.

For planning only, add72 fallback rounds (45 GNOT/key) and one posting-day reserve
(30 GNOT/key): target205.625/key from that observation. Indicative extra funding
would be63.374100,63.374100 and63.575000 GNOT, total190.323200 plus0.075 transfer
fees. These are estimates, not current transfer instructions: later successful
posts and skipped runs change the balances. Re-query and show exact commands
before any transfer. The old statement that143.125/key covers every window plus
reserve no longer applies at the tighter cadence.

Dev was220.960754 GNOT at that observation. Funding the full conservative target
would leave30.562554 before local Demo costs. Budgeting every remaining primary
and fallback Demo slot at the maximum may reduce that below the20-GNOT dev
reserve, so refresh the full plan before fallback funding; do not count future
faucet claims. Mainnet's separate60-GNOT deployment budget is real mainnet money
and cannot be paid using these testnet balances.


## 09:33 UTC bank/runway update

Latest verified balances after the next real market round: attester1 **141.578900**,
attester2 **141.578300**, attester3 **140.974400 GNOT**; dev **220.860754**.
At30 GNOT/key/day these cover4.719297,4.719277 and4.699147 active posting days.
From this observation the remaining primary window needs at most199 half-hour
rounds,124.375 GNOT/key, so all three cover December16 13:00 without another
transfer. The30-minute budget does not imply GitHub actually delivered those
runs: only manual dispatches have been observed since the schedule change.

For a conservative future fallback+one-day reserve, add45+30 GNOT/key:
target199.375 each, indicative extras57.796100 /57.796700 /58.400600 from dev,
total173.993400 plus0.075 transfer fees. This would leave46.792354 in dev before
remaining Demo costs, enough for the20-GNOT reserve plus the remaining Demo
posting ceiling at this observation. These are planning figures only; no transfer
was made. Re-query balances and display exact commands before moving funds.
[Latest bank evidence](oracle-robustness/balances-final-resumed.json).
