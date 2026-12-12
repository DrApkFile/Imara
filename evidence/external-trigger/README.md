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
