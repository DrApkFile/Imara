# GPAS investigation — December12, 2026

## Exact status at20:36 UTC

The Onyx oracle is **submitted and inert, with no public checker verdict**.
This is not an observed compile, lint or policy rejection, and public evidence
does not establish that a human reviewer has taken it up.

- Path: `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/rehearsal/oracle/v1`.
- Inclusion: block1805481, **2026-12-12T11:51:53.946289010Z**, from its block
  header. The local command began11:51:28; that is not its inclusion time.
- Confirmed transaction: `n5E3E/kLish/tj2vb5F+vxYYWIRDakLDXYrQu+Lh++Y=`.
- `vm/qpkgmeta_json`: `status:"inert"`, `pending:true`,
  `reason:"waiting for a package approver to enable it"`, max deposit2000000ugnot.
- `vm/qinertpaths` with the deployer's Imara prefix lists that exact oracle.
- [Exact GPAS lookup](https://gpas.onyx.testnets.gno.land/?path=gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/rehearsal/oracle/v1)
  returned HTTP404 with `No package <exact path> is known`.
- [Onyx checker](https://gpas.onyx.testnets.gno.land/) reports **degraded**,
  last pass **2026-12-12T05:11:28Z**. Its last pass predates our submission.
  It does not expose a verdict/error for this package. The operator's internal
  reason for the stalled checker is not public; do not invent one.
- Minimum observed pending time: **8h44m30s**, still no activation timestamp.

All bodies/status codes/timestamps are retained next to this file, including
the404 body and RPC timeouts. `status-summary.json` separates observations from
unknowns. Current inert status has no implication that local tests failed.

## Mainnet differs operationally

[Mainnet GPAS](https://gpas.gno.land/) reported **automatic**, last pass
**20:35:58 UTC**, rather than degraded. Mainnet RPC confirms the submission
policy is `inert`: successful addpkg still needs enabling, but passing packages
are currently approved automatically. This snapshot does not guarantee an SLA
or prove the same mode will hold on deployment day.

All three planned Imara mainnet paths are absent; imara-dev mainnet balance
is the empty bank-balance string (zero GNOT). No mainnet transaction was signed
or broadcast. Exact responses are in `mainnet-*-meta.json`,
`mainnet-policy.json`, `mainnet-balance.json`, and `mainnet-gpas-index.html`.
The extra Onyx policy/mathematics metadata reads timed out; those attempts are
retained rather than substituted with an unrecorded successful answer.

## Timing and disposition

The original reused Onyx mathx dependency was submitted at
**December8 08:34:21.361880878 UTC**. GPAS records a passed verdict at08:34:26,
**4.638119122 seconds later**. The first recorded successful qeval completed
08:36:26.085832, so it was active by **124.723951122 seconds** after inclusion.
A verdict timestamp is not an activation transaction timestamp; exact
activation remains unsampled. Original logs are in `../spikes/L2-mathx-*`.

The rehearsal oracle remains pending. The rehearsal protocol is absent and has
not been submitted, since its oracle import is inert. Consequently there is
no measured oracle activation, protocol approval time, new protocol storage,
or protocol action cost to add to the budget. The last provisional23-GNOT
deploy estimate /32-GNOT command-cap reserve remains provisional.

The [runbook](../../briefing/MAINNET_RUNBOOK.md) now submits independent mainnet
mathx and oracle back-to-back once funded and individually approved, with no
wait between their submissions for activation; it submits protocol immediately
after both are active. It records timing observation intervals and escalates
after2 hours or immediately on a degraded checker. Each mainnet transaction
still needs its exact command, gas, fee, maximum deposit and separate explicit
yes. No funding arrival or runbook edit constitutes signing authorization.

An operator question is drafted in
[GPAS_DISCORD_DRAFT.md](../../briefing/GPAS_DISCORD_DRAFT.md). **Not posted.**
Resubmitting unchanged code under another path is not a fix for an unknown
verdict/degraded checker. If a rejection is later exposed, preserve its exact
reason, fix/test the actual cause, and deploy a new immutable rehearsal path.

## Local validation

The submitted rehearsal oracle's three production file bodies match the public
addpkg transaction byte-for-byte; `submitted-production-comparison.json`
records file digests and the transaction hash. This is body-containment proof,
not a parsed proof of file-set equality. Production source was not changed or
resubmitted during this investigation.

`gno lint` was rerun successfully on mathx, the minimal oracle, the mainnet
protocol variant and the rehearsal oracle. The full Gno suite passed379 tests before
the investigation commit, as required by AGENTS.md. Strict lint with
`-auto-gnomod=false` also passed on all four packages.

The upstream approver's `verify-one` child passed all four candidates using
production-only strict typechecking and preprocessing. Verification after the
ready marker took0.026s mathx,0.235s mainnet oracle,0.261s rehearsal oracle,
and0.533s protocol, below the upstream default10s verification budget.
Preparation was bounded to60s separately and completed within23.605s in the
slowest case. These timings are local observations, not a mainnet performance
guarantee or GPAS approval.

The protocol check explicitly seeded the two planned mathx/oracle dependencies
from local source because they are absent on mainnet; other user-library
imports resolved from mainnet RPC. It checks the planned source composition,
not a currently deployable protocol before its imports activate. The other
three candidates needed no seeded chain imports. `production-checks.json` and
per-candidate logs preserve commands, source version, input digests, readiness
timings and exit codes. The verify-one child takes no signer/keybase and cannot
broadcast. Input JSON was generated from each directory's public `.gno` files
and gnomod; Type is restated as MPUserAll by the child, and production-only
filtering excludes test files.

The final direct Onyx metadata read timed out; the Vercel Onyx proxy attempt
returned502. These failures are retained in `onyx-oracle-final-meta.json` and
`onyx-oracle-vercel-meta.json`. They are not substituted for a newer successful
status; the last confirmed inert observation remains20:36 UTC.

The upstream [approver source](https://github.com/gnolang/gno/tree/296f29ac3a70e2110bdc84c0975aa43625b31132/contribs/gpao)
uses strict production-only typechecking plus preprocessing, rather than
running the package's test suite. Its documented distinction between rejected,
pending/unavailable, and unknown reinforces why a checker outage must not be
reported as a code rejection. The live GPAS deployment's exact build/config is
not exposed by its status page; local checks cannot certify that configuration.

Official [deployment documentation](https://docs.gno.land/builders/getting-started/#deploy-to-a-shared-network)
directs submitters to GPAS for exact-path refusals. Raw local commands and
upstream source commit are recorded with the check results.
