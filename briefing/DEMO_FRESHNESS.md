# Keeping Demo fresh without giving CI the deployer key

December 12, 2026. Options only; **no replacement realm, feeder key or timer has
been deployed/created**. imara-dev was never exported or uploaded to GitHub.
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
| Existing Demo3, local timer | No deployment; normal refresh fee only | Measured **1.2 GNOT/day**, capped **1.68/day**, at 48 refreshes/day | **15–30 min** for local timer, cutoff and failure-log checks | Keeps current positions and URL. The local machine/host must remain awake and online; CI gets no key. |
| New Demo4, separate testnet-only demo-feeder | **31 GNOT** deployment allowance + **0.025 GNOT** funding transfer fee + feeder working balance (e.g. **2 GNOT/day** reserved); initial setter allocation must be measured | Approximately **1.2 GNOT/day**, cap **1.68/day** if the same overwrite behavior holds; verify after deploy | **1–2 h** implementation/tests/frontend switch plus **5–15 min** routine deploy/verification work; activation queue can take longer | Reliable unattended workflow without imara-dev. Only the new feeder key enters GitHub Secrets. Existing Demo3 positions remain there. |
| New Demo4, longer freshness (e.g. **75,000 blocks**) | **31 GNOT** deployment allowance + one local refresh ≤**0.035 GNOT** | One local refresh before the December17–18 fallback rather than 48/day; additional refreshes only as needed | **45–90 min** changes/tests/frontend switch plus **5–15 min** routine deploy/verification; activation queue additional | Lowest recurring chain cost. At the observed rate 75,000 blocks is about **3.13 days**, not a wall-clock guarantee. Explicitly label fixed $1 DemoFeed and show its real height/age. No CI signing key required. |

Deployment, initial refresh, seed collateral and any feeder funding each need
their exact command/amounts shown first; **no deployment until user approval**.
The existing Demo3 remains available as a separate historical instance. Changing
the default Demo URL requires explicit handling of old positions and unfinished
forms, not pretending the old assets moved to the replacement realm.

**Cheapest now:** keep Demo3 and refresh locally. **Cheapest recurring cost if
one replacement deployment is acceptable:** the longer explicitly labelled Demo
freshness window. **Best unattended option with unchanged 900-block staleness:**
a separate demo-feeder signer; keep it entirely separate from mainnet keys.

For a two-day period, local/feeder posting at the measured fee is **2.4 GNOT**
(**3.36 GNOT cap**), versus ≤0.035 GNOT for one long-window refresh, before the
replacement deployment cost. Over just December17–18, redeploying solely to save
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
- Gate all automated Onyx posting by the existing stop at **December16 13:00 UTC**
  and fallback **December17 12:00 UTC–December19 00:00 UTC**. New judging coverage
  outside those windows needs an explicit user instruction.
- No dev mnemonic/private armor/password in GitHub. The earlier disabled dev-key
  runner proposal was removed after the user's decision; no such Secret existed.
