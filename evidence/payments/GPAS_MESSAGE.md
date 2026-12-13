# Draft only — not posted

Hi, could someone check the Onyx package approver? GPAS reports degraded, with
its last checker pass at 2026-12-12 05:11:28 UTC. Our two new IMD payments
packages were successfully submitted on December 13, but chain metadata says
inert / waiting for a package approver, and both GPAS exact-path lookups say
no package is known:

- `gno.land/p/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/payments/v1` — block 1824971
- `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/tipjar/v1` — block 1825114

The example depends on the library. Local Gno lint is clean and all 405 tests
pass, including 26 new payments tests. We haven't observed a rejection verdict.
Is the checker expected to resume automatically, or is operator action needed?
Thanks!
