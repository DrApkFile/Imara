# Usage snapshots

From the repository root, using Node 24:

```sh
node scripts/usage/snapshot.mjs
```

This makes public read-only queries to the official Onyx indexer. It cannot
access keys or submit transactions. It writes `web/public/usage/onyx-live.json`
and `onyx-demo.json`, keeping chain, realm, block coverage and read time with
each snapshot. Existing snapshots resume at their completed coverage height.
The first scan starts at the recorded Live publication block 1733352, before
Demo3 publication; exact realm paths isolate both histories.

The browser starts from these real-chain snapshots (or a newer scoped local
cache), then incrementally scans later indexed transactions. It only replaces a
complete snapshot after finishing the range. Successful protocol events count
opens/deposits/actual redemptions; canonical GRC20 mint events count all IMD
minted, including fees/reserves and IMD later burned. Unique users are distinct
participating addresses, including operators, not unique humans. Closed troves
remain in lifetime opens, and repeated deposits remain in cumulative deposits.

The shared reducer/scanner is `web/src/usageCore.ts`. Onyx silently ignores some
nested realm filters and compound cursors, so it scans simple block ranges,
finishes each boundary block explicitly, and validates exact paths locally.
Incomplete/unverifiable pages fail without publishing partial totals.

The prepared mainnet page has a separate `gnoland-1` cache and fixed mainnet
indexer proxy; it starts from the mainnet realm's own publication metadata once
all configured mainnet paths are live. No Onyx snapshot is reused as mainnet
activity. Indexer lag is displayed; there is no assertion of real-time coverage.
