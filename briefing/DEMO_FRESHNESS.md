# Current handover: hosted submission

The December13 follow-up replaces dependence on the local timer with bounded,
locally pre-signed Onyx Demo calls submitted by hosted runners. The imara-dev
key stays local. See [HOSTED_DEMO.md](HOSTED_DEMO.md). The local recovery and
earlier option estimates below are retained as dated evidence.

## Earlier local operation and option history

> Current authorization (December13): Demo3 refreshes continuously every20 minutes
> until **2026-12-22 00:00 UTC**, with no December16–17 pause. The older options
> and measurements below are retained as history. See the
> [verified recovery and funding report](../evidence/feed-recovery-20261213/README.md).
> imara-dev remains local; no key export to CI. Keep the host awake/online.

# Keeping Demo fresh without giving CI the deployer key

December 12, 2026. **Selected: existing Demo3 with a local systemd user timer.**
The timer is installed and enabled; no replacement realm or feeder key was made.
imara-dev was never exported or uploaded to GitHub. Longer freshness is deferred
until after mainnet if time and funds remain. The other options below remain
estimates, not authorized deployments.
All options below are **Onyx testnet only**. Mainnet remains the separate MN0
read-only plan. Nothing here authorizes a deployment or a mainnet transaction.

## What exists and what it costs

Current Demo3 is immutable, accepts SetDemoPrice only from imara-dev, and expires
after **900 blocks**. A measured Onyx 900-block interval was **54m06s**; block
times vary. Changing its setter or freshness requires a **new version path**,
not a configuration update to the deployed realm. Existing Demo balances/troves
would remain at Demo3 and would not migrate automatically.

The approved local $1 refresh at height **1797550** used **4,053,697 gas**, paid
**0.025 GNOT** and had **zero net storage deposit** (dev balance
221.010754 → 220.985754). Hash:
`sZk5k/xQ+mAr0BzV3OSO1fsVrUt451ATAJ9HgwUUFYg=`.
The subsequent user-directed refresh uses the displayed command with
20M gas, 0.025 GNOT fee and a **0.01 GNOT storage cap**, maximum **0.035 GNOT**.
Its result is recorded separately in
[demo-local-user-refresh.json](../evidence/oracle-robustness/demo-local-user-refresh.json).
The attempted lower-gas simulation timed out; no lower fee is presented as tested.

## Options and estimates

Engineering time is an estimate, not elapsed work or an approval-queue guarantee.
New-package budgets use the recorded 10-GNOT deployment fee and a conservative
13.5086-GNOT storage proxy from the similarly sized v2 realm. Thus
`(10 + 13.5086) × 1.30 = 30.56118`, rounded to **31 GNOT per replacement realm**.
Exact size/gas must be measured from the eventual build before requesting approval.
The old 100-GNOT max-deposit was a cap, not measured storage expense.

| Option | One-time Onyx budget | Ongoing Onyx cost | Engineering time estimate | Consequence |
|---|---:|---:|---|---|
| Existing Demo3, local timer (selected) | No deployment; normal refresh fee only | Measured **1.8 GNOT/day**, capped **2.52/day**, at 72 refreshes/day | Implemented and tested | Keeps current positions and URL. The local machine/host must remain awake and online; CI gets no key. |
| New Demo4, separate testnet-only demo-feeder | **31 GNOT** deployment allowance + **0.025 GNOT** funding transfer fee + feeder working balance (e.g. **2 GNOT/day** reserved); initial setter allocation must be measured | Approximately **1.2 GNOT/day**, cap **1.68/day** if the same overwrite behavior holds; verify after deploy | **1–2 h** implementation/tests/frontend switch plus **5–15 min** routine deploy/verification work; activation queue can take longer | Reliable unattended workflow without imara-dev. Only the new feeder key enters GitHub Secrets. Existing Demo3 positions remain there. |
| New Demo4, longer freshness (e.g. **75,000 blocks**) | **31 GNOT** deployment allowance + one local refresh ≤**0.035 GNOT** | One local refresh before the December 17–18 fallback rather than 48/day; additional refreshes only as needed | **45–90 min** changes/tests/frontend switch plus **5–15 min** routine deploy/verification; activation queue additional | Lowest recurring chain cost. At the observed rate 75,000 blocks is about **3.13 days**, not a wall-clock guarantee. Explicitly label fixed $1 DemoFeed and show its real height/age. No CI signing key required. |

Deployment, initial refresh, seed collateral and any feeder funding each need
their exact command/amounts shown first; **no deployment until user approval**.
The existing Demo3 remains available as a separate historical instance. Changing
the default Demo URL requires explicit handling of old positions and unfinished
forms, not pretending the old assets moved to the replacement realm.

**Cheapest now:** keep Demo3 and refresh locally. **Cheapest recurring cost if
one replacement deployment is acceptable:** the longer explicitly labelled Demo
freshness window. **Best unattended option with unchanged 900-block staleness:**
a separate demo-feeder signer; keep it entirely separate from mainnet keys.

For a two-day period, selected local posting costs **3.6 GNOT measured**
(**5.04 GNOT cap**), versus ≤0.035 GNOT for one long-window refresh, before the
replacement deployment cost. Over just December 17–18, redeploying solely to save
refresh fees costs more GNOT than keeping the current realm with a local timer.

## Boundaries for any later implementation

- Preserve the live Clarion adapter and Live frozen behavior. These are Demo-only
  changes, clearly labelled artificial fixed-price demonstrations throughout.
- A feeder-enabled realm should recognize only a dedicated new public address
  in addition to the existing demo administrator if needed for liquidation
  demonstrations. The scheduled feeder must submit only $1 to this exact new
  Demo path. Consider a dedicated fixed-$1 heartbeat function so CI cannot
  overwrite an intentional temporary demo scenario with another arbitrary price.
- Do not silently extend Demo3's expiry in the web parser: on-chain freshness
  remains authoritative. A longer window must actually be a reviewed contract
  constant in a new Demo realm, tested at its expiry boundary.
- Gate all automated Onyx posting by the existing stop at **December 16 13:00 UTC**
  and fallback **December 17 12:00 UTC–December 19 00:00 UTC**. New judging coverage
  outside those windows needs an explicit user instruction.
- No dev mnemonic/private armor/password in GitHub. The earlier disabled dev-key
  runner proposal was removed after the user's decision; no such Secret existed.

## Installed systemd user timer

Source units: `scripts/systemd/imara-demo-refresh.timer` and
`imara-demo-refresh.service.in`; install with
`bash scripts/attester/install-demo-timer.sh`.
The script signs only onyx-1, the fixed Demo3 realm and fixed $1 DemoFeed, with
20M gas,25000ugnot gas fee and10000ugnot maximum storage deposit. It refuses CI.
Canonical RPC preflight retries; a current official-indexer Onyx header is an
explicitly logged read-only status alternative. The CLI still broadcasts only
to the canonical Onyx RPC. It never retries an uncertain broadcast.

```ini
[Timer]
OnCalendar=2026-12-12..15 *:00,20,40:00 UTC
OnCalendar=2026-12-16 00..12:00,20,40:00 UTC
OnCalendar=2026-12-17 12..23:00,20,40:00 UTC
OnCalendar=2026-12-18 *:00,20,40:00 UTC
Persistent=true
AccuracySec=1s
RandomizedDelaySec=0
Unit=imara-demo-refresh.service
```

```sh
systemctl --user status imara-demo-refresh.timer imara-demo-refresh.service
systemctl --user list-timers imara-demo-refresh.timer --all
journalctl --user -u imara-demo-refresh.service -n 30 --no-pager
tail ~/.local/state/imara/demo-feed/demo-feed.log
# Stop future runs, and any currently running service:
systemctl --user disable --now imara-demo-refresh.timer
systemctl --user stop imara-demo-refresh.service
```

Logs are private JSON files under `~/.local/state/imara/demo-feed/runs/`, plus
`demo-feed.log`; failures say **DEMO REFRESH FAILED**. A pending broadcast intent
prevents resubmission until read-only reconciliation. Persistent=true catches a
missed run on wake; a sleeping/offline host cannot keep the price fresh while
asleep. Onyx's900-block check remains authoritative.

Initial installation attempts failed at the RPC account lookup before broadcast,
with no new transaction or fee. After RPC recovery, the local refresh succeeded
at height1799866 (06:19 UTC); the06:20 scheduled timer run succeeded at1799875.
Each used4,053,687 gas and cost0.025 GNOT, with zero net storage charge verified
by the0.05-GNOT combined bank delta. The fresh fixed-$1 price, correct user IMD
balance and reload behaviour were verified on Vercel desktop/mobile:
[production screenshots and checks](../evidence/adena-real/vercel/).
Exact hashes and results are in DEPLOYMENTS.md. Failed runs remain in evidence.


09:31 UTC follow-up: RPC outages caused additional failed runs. The08:00 timer
refresh landed; an08:20 broadcast timeout held later signing until a complete
chain/mempool/bank reconciliation established no matching included or pending
transaction. The intent was archived with evidence, then the approved09:30 local
refresh landed at1803095. Fresh Demo on Vercel was verified again in
[evidence/adena-real/vercel-resumed](../evidence/adena-real/vercel-resumed/).
The timer remains enabled; failure logs and pending holds are deliberate. Its
20-minute cadence handles one late slot at observed block times, but cannot
provide continuous freshness through prolonged RPC outage or host downtime.

## December13 local recovery

Both timers remained enabled. The laptop suspended December12 16:35:53–20:19:35
UTC, and Persistent=true ran the missed Demo refresh on wake. That attempt hit
DNS/RPC failures. Later attempts repeatedly failed gnokey's account read before
broadcast. A23:20 UTC request timed out after reaching broadcast; the23:40
timer run verified a newer fixed-$1 height on-chain and cleared the pending
intent without resubmission. A separate read-only check found no pending intent
before the requested23:45 UTC refresh. Exact logs and the confirmed receipt are
in [demo-recovery](../evidence/demo-recovery/README.md).

The local runner now retries transient canonical RPC, official-indexer and
render reads three times with2/4-second backoff, retaining the last failure
reason in **DEMO REFRESH FAILED**. JSON-RPC errors are read failures too.
Syncing status is checked again with backoff; both boolean false and string
`false` are recognized. A wrong chain cannot be overridden by an indexer answer.

gnokey's own account read can still fail after a successful status preflight.
Only an explicit `query account` failure frame before signing/broadcast may
retry, at most3 attempts. Any broadcasting-bytes trace, receipt/hash, positive
height, timeout or unclassified outcome retains the pending intent and blocks
resubmission. All retry attempts recheck the approved posting window. A known
prebroadcast failure removes only its proven-unused intent before waiting.
The maximum charge remains one refresh per invocation, capped0.035 GNOT.

Confirmed transactions keep their hash while readback is retried without
resubmitting. Reconciliation can also read the stored Demo height and fixed-$1
value after expiry, so a stale prior write is not confused with an unresolved
broadcast. A different stored value does not clear the hold. Reconciliation
returns without signing a new transaction.

The installed service timeout is10 minutes, allowing the bounded read/account
attempts to finish within the20-minute cadence; there is no systemd restart
loop. The lock prevents overlapping signing. Persistent=true and the approved
cutoff/fallback dates are unchanged. Keeping the laptop asleep still prevents
local execution until wake.

An `inactive (dead)` oneshot service between runs is normal. Check that its
timer is `active (waiting)` and enabled; a failed run does not disable that
timer. The journal/per-run log distinguishes a failed read from an unresolved
broadcast, rather than treating every failed invocation as a stopped timer.

Before judging, run:

```sh
python3 scripts/attester/health.py
```

It prints real Live/Demo age and fresh counts, distinguishing FROZEN from
UNREACHABLE. It never opens a key file or sends a transaction. The script and
public evidence may be committed; imara-dev and all private material remain
local. No new GitHub Secret or Demo signing workflow was created.
