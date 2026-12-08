# Imara: pitch and evidence

**One line:** borrow dollars against your GNOT without selling it, from a contract nobody can ever change.

**Name:** Imara (Swahili: firm, steady, strong). Token: IMD (Imara Dollar). Savings share: sIMD.
Name check 2026-12-08: no crypto protocol called Imara found; "IMRA" is a Bitwise fund ticker,
so we avoid that ticker.

**Problem:** Gno.land has no dollar. IBC is not live, so no bridged USDC. GNOT holders can only hold or sell.

**Why only on Gno:** code at a package path can never change, so the "immutable money" promise
(no admin, no upgrade, no vote) is enforced by the chain itself, and anyone can read the code in gnoweb.
Composes with Clarion (price) and GnoSwap (market).

**Evidence (honest):**
- Bucket Protocol (Sui, 2023) won gold in DeFi & Payments at the Sui x KuCoin Labs hackathon, but it
  was an existing, funded, audited project already live on mainnet. Weak evidence for a from-scratch build.
- MeiChain won 1st in the Cosmos challenge of the Gitcoin Cross-Chain Hackathon (Apr–May 2020):
  lock ATOM, borrow MEI, liquidate, on a test environment. Closest from-scratch match, but old.
- Many stablecoin hackathon entries win nothing. Winners showed a full live loop and used their chain's own pieces.

**Competition at Gnome Tavern (2026-12-08):** no stablecoin, CDP or order book entry found.
Tavern Finance has lending without liquidation and an owner-set price.
