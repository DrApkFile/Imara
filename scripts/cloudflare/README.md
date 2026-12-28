# Imara attester trigger — Onyx only

This dedicated Worker dispatches only `DrApkFile/Imara`, `attester.yml`, `main`.
Cloudflare cron is `7,27,47 * * * *` UTC. The local systemd backup is5 minutes
later at12,32,52; GitHub cron at17,37,57 is the third fallback. Signing and all
three Onyx attester mnemonic Secrets remain in GitHub. imara-dev is never in CI
or Cloudflare. The Worker contains no chain client or price input.

The hosted Live job runs until **2027-01-31 00:00 UTC** (restarted 2026-12-28; Demo stopped at 2026-12-26 00:00 UTC)
(exclusive), with no December 16–17 gap. Actual signing checks this window before
every call. Demo uses locally pre-signed fixed calls held in GitHub Secrets,
without the imara-dev key. Cloudflare dispatches both jobs; GitHub cron is the
hosted fallback. Local timers remain stopped. See [hosted Demo](../../briefing/HOSTED_DEMO.md).

## Existing Cloudflare account

`npx wrangler whoami` succeeded using the existing OAuth session. This project
pins account `ac34ec784dce8f5936ea5faa2160fb86`. Only the NEW Worker named
`imara-attester-trigger` is deployed; no other Worker/project/route is modified.
Do not run login again while this session works.

```sh
cd ~/Documents/projects/bounties/imara/scripts/cloudflare
npm ci
npm test
npx wrangler deploy --config wrangler.toml
```

## User enters the GitHub PAT privately

GitHub profile → Settings → Developer settings → Personal access tokens →
Fine-grained tokens → Generate new token. Name `imara-attester-trigger`, expiry
after December 22, 2026, resource owner `DrApkFile`. Select **Only select repositories**
→ **Imara**. Under Repository permissions choose **Actions: Read and write**;
Metadata read is automatic. No other write permission is required. Generate it.

After the new Worker and skip-aware workflow are ready, run locally:

```sh
cd ~/Documents/projects/bounties/imara/scripts/cloudflare
npx wrangler secret put GITHUB_TOKEN --config wrangler.toml --name imara-attester-trigger
```

Paste the PAT only into Wrangler's secret prompt. Never into chat, a command
argument, source, a `.env` file or an evidence log. The agent checks only secret
names/metadata and HTTP outcomes, never the token value.

The manual `/trigger` endpoint has a separate generated local credential,
`MANUAL_TRIGGER_TOKEN`, stored privately outside the repo and bound only to this
Worker. `provision-manual.py` installs it via private stdin without displaying
it. `trigger-manual.py <worker-url>` invokes the protected endpoint without
reading the GitHub PAT. Public GET is a readiness check; unauthenticated requests
cannot dispatch. Do not publish the local manual credential.

```sh
python3 provision-manual.py
python3 trigger-manual.py https://imara-attester-trigger.<account-subdomain>.workers.dev
python3 watch-events.py --output ../../evidence/external-trigger/worker-events.jsonl
```

## Bot decisions and costs

Each run fetches fresh real market quotes from at least3 attempted independent
sources, keeps the existing3% median guard and requires2 agreeing fresh sources.
For each signer, inspect its own actual Clarion submission and current Onyx
height. Skip only if age<450 blocks AND absolute market move<0.5% of its own
previous price. Exactly450 blocks or0.5% posts; missing own sample posts. Future
or malformed sample state refuses. Other signers' samples never stand in for
that signer's own sample. Verify fresh quorum even after mixed post/skip rounds.
Skips sign nothing and spend0 GNOT; no password load when every signer skips.

Each actual post retains20M gas,25000ugnot fee,600000ugnot maximum storage,
maximum0.625 GNOT/key. All216 daily trigger opportunities could require posting
if prices move sufficiently: conservative135 GNOT/key/day,405 total/day.
Stable-market skips reduce actual expenditure; this is not a fixed daily bill.
The local backup avoids overlapping active jobs. After a successful round it
rechecks real market data and each signer: a later heartbeat or market move
still dispatches, and an all-skip plan costs zero. Failed local reads delegate
to the independent guarded GitHub checks, never to local signing. Global GitHub workflow concurrency serializes all three sources.
Re-query balances and update the funding plan before any transfer; never claim
that all future price moves are free.

## Local dispatch backup

```sh
bash scripts/attester/install-trigger-timer.sh
systemctl --user enable --now imara-attester-trigger.timer
systemctl --user status imara-attester-trigger.timer imara-attester-trigger.service
systemctl --user list-timers imara-attester-trigger.timer --all
journalctl --user -u imara-attester-trigger.service -n30 --no-pager
# Stop future/current backup runs:
systemctl --user disable --now imara-attester-trigger.timer
systemctl --user stop imara-attester-trigger.service
```

Run installation from the repository root. The unit pins the discovered `gh`
executable. It dispatches the same workflow using the existing local GitHub CLI
login; it never invokes gnokey or handles an attester key. Each run appends public
metadata to `~/.local/state/imara/attester-trigger/dispatch.log`, mode0600.

## Verification

Worker logs record origin, planned/actual trigger time, response status204 and
GitHub request ID; never headers or token values. Cloudflare's ref-only dispatch
is labelled external in GitHub; correlate creation time with the Worker log.
Local backups pass `trigger_source=local-backup` and their request time; native
GitHub schedules are labelled github-cron. Keep these distinct in evidence.

After one protected manual invocation, observe3 consecutive actual Cloudflare
cron events and their corresponding GitHub jobs. Record each signer's post/skip
reason, transaction hash and actual gas/storage cost; an all-skip round costs0.
Poll the real Vercel Live view for a full hour and preserve snapshots/failures.
Do not replace missing live samples with fixture screenshots. Cron changes can
take up to15 minutes to propagate, so a config file alone is not delivery proof.

Sources: [GitHub PAT setup](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens),
[workflow dispatch permission/API](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event),
[Cloudflare cron](https://developers.cloudflare.com/workers/configuration/cron-triggers/),
[Worker secrets](https://developers.cloudflare.com/workers/configuration/secrets/).


## Mainnet trigger

`wrangler-mainnet.toml` and `mainnet-worker.mjs` run a **separate** Worker,
`imara-mainnet-attester-trigger`, at the same :07/:27/:47 cadence. It dispatches
only `mainnet-attester.yml` on `main`, holds no chain keys, and stops at
2027-01-03 00:00 UTC (restarted 2026-12-27 after the December 26 stop; the signers cannot be topped up while GNOT transfers are halted, so it stops before their gas runs low). `IMARA_MAINNET_ENABLED` is `"true"` in the toml since the
mainnet launch on 2026-12-16. Deploy and give it its own copy of the
Actions-write PAT:

```sh
npx wrangler deploy --config wrangler-mainnet.toml
npx wrangler secret put GITHUB_TOKEN --config wrangler-mainnet.toml
```

Its public URL reports only `dispatch_enabled` and `token_configured`, never
the token. Both must read `true`. The GitHub cron at :17/:37/:57 is the fallback.

The three separate `IMARA_MAINNET_ATTESTER_{1,2,3}_MNEMONIC` repository Secrets
are installed using encrypted GitHub submission from local private backups.
They are not Onyx keys and are not imara-dev. Only the workflow's `sign` job
reads them, and it runs only when the repository variable `IMARA_MAINNET_SIGNING`
is `true` as well as `IMARA_MAINNET_ATTESTERS_ENABLED`. That variable is set only
after the owner's yes to automatic mainnet posts; deploying this Worker or
dispatching the workflow is not that yes.

See [mainnet automation preparation](../../briefing/MAINNET_AUTOMATION.md).
The user confirmed the existing Onyx Worker's PAT expires next year; the old
December 20 expiry suggestion was documentation, not the installed token's
observed expiry. No token replacement was necessary and its value was not read.
