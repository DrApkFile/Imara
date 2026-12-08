# Live spikes (Codex runs these first, day 1)

Research could not reach Onyx. These close the LIVE: UNVERIFIED items in
briefing/REALITY_SPIKES.md. For each: write PASS/FAIL, commands, tx hash, gas used into
REALITY_SPIKES.md (append a "Live results" section) and save raw output in evidence/spikes/.

L0 Toolchain: install gno, gnokey, gnodev from current docs.gno.land. Record versions in
   briefing/TOOLCHAIN.md. Create testnet-only key `imara-dev`; ask the human to fund it at
   https://faucet.gno.land (Onyx). Run scripts/set-address.sh with its g1 address.
L1 Deploy timing: deploy gno/r/spikes/hello (tiny counter realm with Render). How long until
   callable? Is there a review queue (GPAS)? How do we see its status?
L2 mathx on chain: `gno test gno/p/imara/mathx` then deploy it. Record gas and deposit.
L3 Clarion: query gno.land/r/g1sp8hfpueqz79vydmjya3kzk5rx7pen2pu5nwt0/clarion/oracle/v3
   with vm/qeval: ListFeeds(), GetPrice("GNOT/USD"). Deploy gno/r/spikes/pricecheck that
   imports it and renders the price. Does a cross-realm read work? Gas?
   If no GNOT/USD feed: report it; do NOT submit prices yet (human decides on attesters).
L4 GRC20 + registry: deploy gno/r/spikes/token that creates a GRC20 with
   gno.land/p/nt/grc20/v0 and registers it in gno.land/r/nt/grc20reg/v0. Confirm the registry
   key format (rlmPath.symbol) and that the realm can mint to a user.
L5 GnoSwap: read gno.land/r/gnoswap/pool GetPoolCreationFee() on Onyx; confirm paths of
   pool, position, router, gns, wugnot. Do NOT create a pool yet; report the fee and what
   GNS we would need.
L6 GNOT custody: in gno/r/spikes/vault, Deposit (IsUserCall + OriginSend) and Withdraw
   (RealmSend banker). Try a deposit through `gnokey maketx run` and confirm it is refused.
L7 Block time: sample ChainHeight twice ~10 min apart.

Summary table at the end: spike, result, implication for Imara.
