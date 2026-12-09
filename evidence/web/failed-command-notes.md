# Retained development failures

These are development/verification attempts, not successful acceptance claims.
No browser check signed or broadcast any transaction.

- The first build ran before `src/style.css` had been written and failed with
  `Could not resolve "./style.css"`; see `../r6/web-build-first.log`. Subsequent
  production builds pass.
- Early inspection commands used an incorrect working-directory-relative script
  path, yielding `MODULE_NOT_FOUND`. The failed browser-check log is retained.
  Script artifact paths now resolve relative to `import.meta.url`.
- An initial Playwright navigation waited for the full `load` event and timed out
  after 30 seconds. The inspection switched to `domcontentloaded`, then explicitly
  waited for chain-read completion. Successful captures and decoded page text are
  retained in this directory.
- Early lint runs found an unused import, an unnecessary test-string escape, and
  missing browser/Node globals for `.mjs` QA files. The failed logs remain; the
  corrected final client lint passes.
- The shared Gno redemption test was briefly present in both generated demo3 test
  files during a file split. `../r6/contracts-with-web-vectors.log` retains that
  failure; regenerating demo3 fixed the duplicate and the full contract suite/lint
  then passed (`contracts-final.log`, `contracts-final-lint.log`).

Chain-operation failures and their reconciliation are preserved separately:
`../r6/live-v2/T01/initial/failure.json` records a pre-signing bank query timeout;
`../r6/demo3/T01/initial/01-demo-price.json` records a timed-out submission that
was found successful in block 1733482 and never repeated. See `../M6-demo3.md`.

The final pre-commit Gno run was interrupted before completion and left a partial
`precommit-gno-tests.log` (including interrupted-file padding). It is retained
as-is and is not a passing test claim. The continuation reruns every package
with one worker; its results are in `precommit-gno-tests-resumed.log` and
`precommit-gno-lint-resumed.log`. Client build/lint/unit checks were rerun too.
