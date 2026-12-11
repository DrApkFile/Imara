# Fresh-account and reload verification — December 11

Address: `g18m7y7a9kdq08k07pcv9jfa7p8s24jk4ha54yrf`, funded with 100 Onyx
GNOT by the user-requested transfer. It is a separate account from imara-dev.

## Reproduction and root cause

`before-raw-reads.json` records successful Demo3 params, native balance
100000000ugnot, BalanceOf=0 and SurplusOf=0, together with timed-out GetTrove,
SavingsSharesOf, SPDepositOf and SPGainOf requests. The separate
`get-trove-raw.json` retry returned a valid `{Collateral: 0, Debt: 0}` struct.
Address encoding and zero values are valid. The previous `account()` combined
seven reads with Promise.all, so one failed optional read discarded every
successful field. Its generic form guard then displayed “Position or parameters
unavailable” and disabled Open. Aggregate dashboard reads also gated oracle
health and a global loading flag gated every form.

Each field now publishes independently, keeps unknown values as `—`, and reports
its exact failed read. Open depends on its actual required fields rather than
optional savings/SP/token totals or overall loading. Oracle health is read
independently, and no more than four RPC requests run concurrently. No artificial
zero or price is substituted after a failed read.

Instance URL takes precedence over stored preference. Drafts persist by
instance/page; successful included transactions clear the relevant draft, while
failed transactions preserve it. Silent wallet restoration waits for Adena and
checks the remembered address on Onyx using GetAccount only. Changed, absent,
locked and wrong-chain wallets clear silently; disconnect clears the flag.
Following transaction inclusion, the app waits for a strictly later chain height
before automatically refreshing reads, without another submission.

## Validation

Lint and build pass; 165 web, 243 Gno and 38 attester tests pass.
Chromium, Firefox and WebKit each pass 11 browser scenarios (33 total).
`implementation-verification.json` indexes the raw logs. Browser interaction
cases use explicit wallet/RPC fixtures; their two synthetic signing calls do not
broadcast anything. The real public-address Vercel check is recorded separately.
Early typecheck errors were corrected before the final passing build; intermediate
logs remain alongside the final logs.

At a fresh Demo price of $1, 5 GNOT / 3 IMD is below MCR once the 0.015 fee
and 0.5 reserve are included. It needs 5.2725 GNOT before transaction costs;
6 GNOT / 3 IMD passes. The real DemoFeed was stale during the initial raw read,
so price-dependent actions correctly remain gated by its freshness separately
from account reads.
