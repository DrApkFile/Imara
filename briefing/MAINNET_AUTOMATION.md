# Mainnet attester automation (off until switched on)

Updated 2026-12-16. Nothing here has signed or broadcast anything on
`gnoland-1`. Turning on automatic mainnet posts is a separate decision from the
launch steps in [MAINNET_LAUNCH.md](MAINNET_LAUNCH.md) and needs the owner's
own yes; until then posts are made by hand (launch sheet step 7).

| Layer | What it is | State |
|---|---|---|
| GitHub workflow | `.github/workflows/mainnet-attester.yml`, cron `17,37,57 * * * *` UTC | `plan` job runs only when `IMARA_MAINNET_ATTESTERS_ENABLED` is `true`; `sign` job also needs `IMARA_MAINNET_SIGNING` = `true`. Both variables are unset/false |
| Cloudflare | `imara-mainnet-attester-trigger` (`scripts/cloudflare/wrangler-mainnet.toml`), cron `7,27,47 * * * *` UTC, dispatches the same workflow | Deployed 2026-12-16; `IMARA_MAINNET_ENABLED = "true"` in the toml. Its public URL shows `dispatch_enabled` and `token_configured` |
| Public planner | `scripts/attester/mainnet_plan.py` | Read-only; no secrets; prints the exact commands and caps |
| Signer | `scripts/attester/mainnet_post.py`, used only by the `sign` job | Written and rehearsed on a local v1.9.0 node (`evidence/local-rehearsal-v1.9.0/signer/`) |
| Keys | Repository secrets `IMARA_MAINNET_ATTESTER_{1,2,3}_MNEMONIC` | Stored; read only by the `sign` job's one posting step |

Signer addresses (not Onyx keys, not imara-dev):

1. `imara-mainnet-attester-1`: `g1nvjgkpzak2kuc732zehp9zs9jczc288q9lprur`
2. `imara-mainnet-attester-2`: `g1wtew5qxgqzt99qspldctzlk4y8mkmzv9dla677`
3. `imara-mainnet-attester-3`: `g16zdeexk6qhtc5vp9vuwh5sjyx6nlw8l7ckgal5`

## What one `sign` run does

1. Refuses outside 2026-12-11 21:47 to 2026-12-22 00:00 UTC, or if any of the
   three secrets is missing or not 24 words.
2. Runs the public planner: all three Imara paths must read `live`, the
   deployed oracle must hold exactly these three addresses, and a fresh
   CoinGecko/CMC/Kraken median is fetched (no saved price).
3. A signer posts only if its own sample is 450 blocks old (about 29 minutes)
   or the market moved 0.5% from it; otherwise nothing is restored or sent.
4. For each due signer: checks its balance covers 3,750 ugnot fee plus
   10,000 ugnot storage cap, restores only that key into a new 0700 folder
   with a random passphrase, checks the address, and sends `Submit` on the
   Imara oracle with the planner's exact command (3,000,000 gas, 3,750 ugnot
   fee, 10,000 ugnot cap). gnokey simulates first, so a post the chain would
   refuse is not sent and costs nothing.
5. Never retries; an unknown outcome is settled by the next run's chain read.
   Mnemonics and passphrases are redacted from all output, the key folder is
   deleted on every exit, and child processes get no `IMARA_*` variables.

gnokey is built in the job from gno v1.9.0, commit
`fc88fda087bf7cc548bf725bde006feff7643ce9`, the version `gnoland-1` runs.

## Cost

Rehearsed: each post costs exactly 3,750 ugnot and stores nothing after the
first. At one heartbeat post per signer every ~29 minutes that is about
0.18 GNOT a day per signer, about 0.9 GNOT each to 22 December. The signer
stops when a balance falls below 13,750 ugnot, so the attesters can never spend
more than the 1.5 GNOT each that launch steps 4 to 6 send them (4.5 GNOT in
total, already inside the launch sheet's 19.9 GNOT).

## Switching it on (owner's yes required)

After the three packages are live and each signer holds its 1.5 GNOT:

```
Settings > Secrets and variables > Actions > Variables:
  IMARA_MAINNET_ATTESTERS_ENABLED = true
  IMARA_MAINNET_SIGNING = true
```

Setting `IMARA_MAINNET_SIGNING` back to anything else stops all signing at the
next run; the `plan` job keeps printing public plans. The Cloudflare trigger is
optional (the GitHub cron alone runs three times an hour) and also needs its
own deploy.
