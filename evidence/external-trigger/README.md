# External trigger verification

Implementation: dedicated Cloudflare Worker7,27,47 UTC, local systemd backup
12,32,52 and GitHub fallback17,37,57. All signing remains in GitHub. Repo-only
GitHub PAT is entered directly by the user into Wrangler. No other Cloudflare
project/Worker is modified. The initial scoped lookup returned Worker-not-found;
the separate Worker was created using the existing OAuth login, with no login.

Before enabling the token/backup:73 Python tests pass locally and with the CI
environment flag;7 Worker tests pass; web lint/build and182 tests pass; Gno243
passes in `gno-before-deploy.log`. Worker dry-run, deployment and its protected
manual credential provisioning succeeded. All local secret comparisons found
zero matches in changed files. The local dispatch units are installed/validated,
with enablement waiting until the skip-aware workflow is pushed.

A read-only market/decision preview refused after RPC read timeouts, with no
signing. Its failed log remains in `market-plan-before.log`.

The one-hour Vercel observation and3 consecutive actual Cloudflare cron runs
are not yet claimed. Later records will establish their dispatch/job times,
per-key post/skip decisions and actual GNOT spent. Cron configuration or a
successful dry-run is not proof of delivery.


Manual Worker dispatch returned204 at11:24:31 UTC and Cloudflare cron returned
204 at11:27:26 UTC. Corresponding GitHub runs reached the bot, but the new empty
feed parser rejected Gno's actual zero-value string `( string)\n(true bool)`.
The parser now treats that as an ordinary empty feed needing all three posts;
the actual response and regression test are retained. The updated bot suite is
77 tests, plus2 log-filter tests and7 Worker tests. Gno243 tests were rerun.
The local11:12 run separately failed RPC preflight with no submissions.

The first Worker request caught a compatibility-date issue: redirect:error is
not supported by the2026-12-12 Workers runtime without a later flag. Use manual
redirect mode and reject every non204 response. Manual invocation now returns
204; no token was re-entered or accessed by the agent. Filtered tails persist
only controlled public dispatch fields and discard all request headers. See
https://developers.cloudflare.com/workers/runtime-apis/request/.

The hour observation is ongoing; failed initial samples are retained, and the
healthy-hour clock starts only at the first actual healthy Vercel oracle read.


## Final checkpoint

See [VERIFICATION.md](VERIFICATION.md) for actual outcomes and remaining blockers.
Three consecutive Cloudflare dispatches returned204; the third attester round
refused on RPC timeouts. The independent90-minute Vercel observation did not
achieve one continuous healthy hour. Final real Vercel screenshots show an
available three-attester price.25 completed runs contain27 confirmed posts,
13.372800 GNOT actual cost. MN1 code/tests and guarded runbook are complete;
the Onyx rehearsal oracle is still inert awaiting package approval.
