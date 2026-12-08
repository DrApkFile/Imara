# AGENTS.md: rules for coding agents working on Imara

Read this file, then `briefing/PRD.md`, then `briefing/REALITY_SPIKES.md` before writing code.
The PRD is the source of truth. If code and PRD disagree, stop and say so; do not silently pick one.

## Project in one paragraph
Imara is a Liquity-style stablecoin on Gno.land: lock GNOT, mint IMD (Imara Dollar), with a
Stability Pool, redemptions at $1, liquidations, a savings vault (sIMD) fed by fees, and an
IMD/GNOT pool on GnoSwap. Hackathon: Gnome Tavern (DoraHacks). Deadline 2026-12-18 01:00 UTC.
Network: Onyx testnet, chain ID `onyx-1`, RPC `https://rpc.onyx.testnets.gno.land:443`.

## Layout
```
gno/p/imara/mathx/   pure maths (done, tested). Do not change behaviour without a test.
gno/r/imara/v1/      the protocol realm (single realm: custody is simpler in one place)
gno/r/spikes/        throwaway spike realms. Never imported by real code.
scripts/             deploy, build-instances, live spikes, attester bot
web/                 web app (Vite + React + TypeScript + Adena)
briefing/            PRD, spikes, decisions, event rules
evidence/            tx hashes, outputs, screenshots named after acceptance IDs (T01, ...)
```
Module paths use the placeholder `DEPLOYER_ADDR`. `scripts/set-address.sh <g1addr>` replaces it.

## Gno rules that matter here (verified 2026-12-08, see REALITY_SPIKES.md)
- Exported state-changing functions are crossing functions: `func F(cur realm, ...)`.
  Tests call them as `F(cross(cur), ...)` with `cur realm` as the test's first parameter.
- Identity: the caller is `cur.Previous().Address()`. Never trust an address passed as an argument
  for authorisation. Never cache `cur` or `cur.Previous()` in state.
- Receiving GNOT: require `cur.Previous().IsUserCall()` AND read `unsafe.OriginSend()`
  (import `chain/runtime/unsafe`). Exactly one coin, denom `ugnot`, amount > 0. Both checks, always.
- Sending GNOT: `banker.NewBanker(banker.BankerTypeRealmSend, cur)` then `SendCoins`.
  Effects first, then transfer (checks-effects-interactions).
- IMD: `grc20.NewToken("Imara Dollar", "IMD", 6, seqid, cur)` from `gno.land/p/nt/grc20/v0`.
  The returned `*PrivateLedger` stays unexported in the realm. Never return it or store it
  where another package can reach it. Register with `gno.land/r/nt/grc20reg/v0`.
- Clock: `runtime.ChainHeight()` (import `chain/runtime`). No wall-clock logic.
- No floats. No `math/big` (not available). Every multiply-then-divide uses `mathx.MulDiv`
  (or `MulDivUp` where rounding must favour the protocol). Check every `ok`.
- Use `gno.land/p/nt/avl/v0` for maps that grow. Bound every loop (PRD §3 limits).
- Read the official security guide in the gno repo: `docs/resources/gno-security-guide.md`
  and `docs/resources/gno-interrealm-v2.md`. The designation-forgery class applies to us.

## Code bar
- Names over comments. Small files by concern: `trove.gno`, `sp.gno`, `redeem.gno`,
  `liquidate.gno`, `savings.gno`, `oracle.gno`, `index.gno`, `render.gno`, `errors.gno`,
  `params.gno`, `config.gno`.
- Panic only with a code from `errors.gno` (closed set, PRD §8), e.g. `panic(ErrBelowMCR)`.
- Rounding: always against the user who is withdrawing or borrowing, never against the protocol.
- Pure helpers (index keys, SP maths, savings share maths) go in pure functions with their own
  tests, so they can be tested without the chain.
- Every state change emits an event via `chain.Emit` with stable keys.

## Tests (non-negotiable)
- Test names state behaviour: `TestRedeem_never_pays_more_than_a_dollar_per_IMD`.
- One test per invariant INV-1..INV-8 (PRD §7), checked after every step of a random
  sequence of operations (property-style, seeded, deterministic).
- Adversarial tests: deposit via MsgRun-style non-user call refused; acting on someone else's
  trove refused; wrong denom / multiple coins refused; savings inflation attack does not steal;
  oracle unavailable blocks price-dependent calls; dust troves refused.
- Acceptance IDs from PRD §11 go in test names where they apply: `TestT02_liquidation_...`.
- Run `gno test ./gno/...` before every commit. Never report a test count you did not run.

## Honesty rules
- Never fabricate data, prices, tx hashes, gas numbers or test results. Show `—` until real.
- No silent fallbacks. If the oracle is down, the UI says "Frozen: price unavailable" and why.
- The README states plainly: testnet only, unaudited, who runs the oracle attesters.
- Keep failed spikes and failed runs in `evidence/`; do not delete them.

## Event rules
- No "Gno" prefix in any project name, path, UI text or branding.
- The live deployment must stay working on Onyx at submission time.
- Package paths are immutable: a fix means a new version path (`v2`). Plan deploys accordingly.
- New packages on Onyx may sit in a review queue. Deploy early.

## Workflow
- Small commits with clear messages. Never commit keys, mnemonics, `.env` or keyring files.
- Before deploying: `gno test`, then `scripts/deploy-onyx.sh`, then record tx hashes in
  `evidence/DEPLOYMENTS.md`.
- New ideas go to `briefing/ROADMAP.md`, not into the build.
