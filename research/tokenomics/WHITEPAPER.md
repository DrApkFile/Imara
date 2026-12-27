---
title: "Imara Whitepaper: Tokenomics of IMD"
subtitle: "How a GNOT-backed dollar on gno.land holds its value, who pays, who earns, and what breaks it"
date: "Draft for review, December 27, 2026"
author: "Imara Labs"
---

# Summary

Imara is a dollar stablecoin on gno.land. You lock GNOT in a loan (a "trove") and mint IMD, the Imara Dollar. Every IMD is somebody's debt, backed by at least $1.50 of GNOT at the moment it is created. Anyone can hand IMD back to the protocol and receive $1 of GNOT for it, less a 0.5% fee. The rules are constants in the deployed code. There is no admin key, no pause switch and no way for the team to change a parameter.

This paper is the tokenomics analysis the gno.land founder asked for. It is organised around five questions that institutional stablecoin analysts ask: what backs the token, what holds the peg, who earns the money, who controls the system, and what happens when things go wrong. We borrow our frameworks from ARK Invest's stablecoin guide, BIS Paper 179, Campbell Harvey's Duke course on stablecoins and Lukka's institutional guide. Every Imara parameter is quoted from the mainnet realm code. Every GNOT price is real market data from Kraken.

The short version:

- **Supply today is zero.** IMD is not preminted. On December 27, 2026 the mainnet realm holds 0 troves, 0 IMD, 0 in the Stability Pool and 0 in savings. IMD only exists when a borrower locks GNOT.
- **The 150% floor sits right at the edge of what GNOT has done.** On December 24, 2026 GNOT fell 32.7% close to close and 43.1% from open to low in one day, after an attacker dumped stolen GNOT. A loan opened at exactly 150% is worth its debt after a 33.3% fall. Loans at 150% would have survived that day only because liquidations could act on the hourly prices before the bottom.
- **Liquidations, not price, are the real defence.** When the price feed is live and liquidations run, our replays of every day of GNOT's trading history show no loan ending short in the Dec 24 crash. When the feed is frozen while the price falls, which is how Imara's code fails safe, loans do end short when it resumes: replaying the actual Dec 21 to Dec 25 fall with the feed off, 10% to 64% of loans end short depending on how carefully borrowers set their ratios.
- **GNOT's market is thin, so IMD must start small.** About $26,000 of selling on December 24 moved GNOT 27% to 35% on Kraken. Our stress tests point to a first borrowing cap of tens of thousands of dollars of IMD, raised as GNOT trading deepens. The current code has no cap, so this needs a new version.
- **The team earns nothing today.** Borrow fees go to savers, redemption fees and liquidated collateral go to Stability Pool depositors, and liquidation bonuses go to whoever liquidates. The team pays to run the price feed. The team has decided that a future version will send a slice of fees to an Imara Labs treasury.
- **The team has set its plans.** A governance token only possibly, and later. Fees split between Earn depositors and a treasury slice. Controls with the team now, a multisig with outside signers later. A borrowing cap tied to GNOT's depth. ATOM as the next collateral, then USDC. All of these need a new version of the protocol, because today's has no admin and cannot be changed.
- **The biggest risk is the price feed.** Three team-run keys post the GNOT price, and any two of them can set it. That is simple and cheap, but it means IMD's safety rests on the team. The team has decided to add outside price posters later and to move to an outside oracle once a solid one runs on gno.land.

We are honest about where Imara stands. It is unaudited. The price feed has been off since December 26. GNOT transfers on gno.land have been halted since December 25 after the wugnot exploit, and new packages cannot be deployed until the chain is upgraded. There is no IMD market on GnoSwap yet. None of this is hidden, and all of it is fixable.

# 1. What IMD is, in plain words

Think of a pawnshop that only takes GNOT and only lends dollars. You hand over $150 worth of GNOT and walk out with up to $100 of IMD. You can spend the IMD, save it or trade it. When you want your GNOT back, you return the IMD you borrowed and the shop gives your GNOT back. If GNOT's price falls so far that your GNOT is worth less than $1.50 for every IMD you owe, anyone may close your loan: your debt is paid off from a shared pool, and the pool keeps your GNOT.

Imara is that pawnshop, written as a gno.land realm. Four pieces make it work:

1. **Troves.** Each address can open one loan. It locks GNOT and mints IMD. The loan must stay at or above a 150% collateral ratio whenever the owner borrows more or takes GNOT out.
2. **Redemption.** Anyone holding IMD can swap it for $1 of GNOT, less 0.5%. The GNOT comes out of the riskiest loans first. This is what stops IMD from trading far below $1.
3. **The Stability Pool.** People deposit IMD here. When a loan falls below 150%, the pool burns IMD to cancel that loan's debt and receives the loan's GNOT in return. Because the GNOT is worth up to $1.50 for each IMD burned, depositors normally come out ahead.
4. **Savings (sIMD).** People deposit IMD and receive shares. The 0.5% borrow fee is minted straight into this vault, so each share slowly grows in IMD.

## 1.1 Where IMD comes from: no premint, no team allocation

IMD is not minted like an ordinary token with a fixed supply handed out at launch. There is no premint, no team allocation and no sale. The code has exactly two minting paths, `OpenTrove` and `Borrow`, and both require locked GNOT that keeps the loan at or above 150%. The burning paths are repaying, closing, redeeming and Stability Pool liquidations.

The code enforces this as invariant INV-1 in the project's design document: total IMD supply equals the sum of all trove debt. Each trove's debt is made of three parts, all minted at once:

| Part of a trove's debt | Who receives the minted IMD | Size |
|---|---|---|
| The amount borrowed | The borrower | What they ask for |
| Borrow fee | The savings vault | 0.5% of the amount borrowed, rounded up |
| Liquidation reserve | A reserve address inside the realm | 0.5 IMD per trove |

So when someone borrows 100 IMD, the realm mints 100 IMD to them, 0.5 IMD to savers and 0.5 IMD to the reserve, and their trove owes 101 IMD. The reserve is burned when the trove closes or is fully redeemed, and paid to the liquidator if the trove is liquidated.

On December 27, 2026 the mainnet realm `imara/v2` shows 0 troves and 0 IMD. The supply will grow only as people choose to borrow.

## 1.2 Where it runs

| Piece | Mainnet path (chain `gnoland-1`) | Source in the repository |
|---|---|---|
| Protocol realm | `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2` | `gno/r/imara/mainnet/` |
| Price oracle realm | `.../imara/oracle/v1` | `gno/r/imara/oracle/` |
| Maths package | `gno.land/p/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/mathx/v1` | `gno/p/imara/mathx/` |
| Payments kit and tip jar | `.../imara/payments/v1`, `.../imara/tipjar/v1` | `gno/p/imara/payments/`, `gno/r/imara/tipjar/` |

All numbers in this paper refer to the code at commit `46a939c` of `DrApkFile/Imara`.

# 2. How we evaluate a stablecoin

We did not invent a scorecard. We used four published frameworks and applied them to IMD.

**ARK Invest, "A Guide To Stablecoins" (four parts, 2025 to 2026).** ARK sorts stablecoins into three designs: fiat-backed, multi-collateral and synthetic dollar models. It judges each on transparency, durability, sovereignty, accessibility and incentives, and it asks a legal question first: is the holder's claim an asset or a debt? We read Part Three (DAI and USDS) in full on ARK's site and Part One through two faithful republications. We did not read Parts Two and Four in full.

**BIS Papers No 179, "Stablecoin 101" (Benigno and Hofmann, December 2026).** The BIS traces each dollar of stablecoin issuance through the balance sheets of the economy and asks who ends up holding the risk. Its point is that the design of a stablecoin decides "macroeconomic incidence". We read about four-fifths of the paper. It is written for fiat-reserve coins, so we adapt its method to crypto collateral in Section 3.4 and say where we do.

**Duke University, "Understanding Stablecoins" (Campbell R. Harvey, Coursera).** Harvey's course gives a risk taxonomy split into macro, market-structure, micro and legal risks, and case studies including MakerDAO's DAI and Terra's UST. We read the full syllabus and module outlines. We did not watch the lectures.

**Lukka, "The Institutional Guide to Stablecoins" (November 2026).** Lukka shows how auditors and institutions test a stablecoin: nine due-diligence dimensions (issuer, reserves, redemption, market, peg, blockchain, counterparty ecosystem, regulation and transparency), a ten-part risk stack, and the proposed FASB test for when a stablecoin counts as cash. We read it in full.

## 2.1 Where IMD fits

| Framework | Question | IMD's answer |
|---|---|---|
| ARK design type | Fiat-backed, multi-collateral or synthetic? | Crypto-collateralised, single collateral (GNOT only). It is ARK's multi-collateral design with one asset. Liquity's LUSD is the closest relative. |
| ARK legal type | Asset or debt instrument? | Neither in the legal sense. IMD holders have no claim on an issuer. They have a code-enforced right to swap IMD for $1 of GNOT out of the riskiest loans, while the system is healthy. |
| Lukka FASB test | On-demand cash redemption, direct with the issuer, segregated 1:1 cash reserves? | Fails all three. There is no issuer, redemption pays GNOT not cash, and the backing is a volatile crypto asset. IMD is not a cash equivalent for accounting purposes and we do not claim it is. |
| Harvey taxonomy | Fiat, gold, crypto-collateralised, algorithmic, hedged? | Crypto-collateralised and over-collateralised, like DAI's original single-collateral version. It is not algorithmic: no IMD is ever minted without collateral. |
| BIS incidence | Who absorbs the risk when supply grows? | GNOT holders and Stability Pool depositors, not banks or bond markets. See Section 3.4. |

## 2.2 The five pillars

The rest of the paper follows five pillars:

1. Backing and collateral: what stands behind each IMD, and how liquid and safe it is.
2. Peg stability and arbitrage: the exact loop that pulls IMD back to $1.
3. Value accrual: where revenue comes from and who captures it.
4. Governance and upgradeability: who can change, pause or fix anything.
5. Stress tests: what happens in a crash, a run, or a liquidity crunch.

# 3. Pillar 1: Backing and collateral

## 3.1 What backs IMD

Every IMD is backed by GNOT locked in a trove. No other asset is accepted. The rules, from `gno/r/imara/mainnet/params.gno`:

| Parameter | Value | What it means |
|---|---|---|
| Minimum collateral ratio | 150% | Opening, borrowing more or withdrawing GNOT must leave the loan at 150% or above. Below 150%, anyone may liquidate it. |
| Borrow fee | 0.5%, once | Charged when IMD is minted, rounded up. There is no ongoing interest. |
| Redemption fee | 0.5% of the GNOT paid out | Redeemers receive $0.995 of GNOT per IMD. |
| Liquidator bonus | 0.5% of the loan's collateral | Paid in GNOT to whoever sends the liquidation. |
| Liquidation reserve | 0.5 IMD per trove | Minted at opening, paid to the liquidator. |
| Minimum net debt | 2 IMD | Smallest loan, excluding the reserve. |
| Redemption batch | 20 troves per call | A single redemption touches at most 20 loans. It can be repeated. |
| Liquidation batch | 10 troves per call | `LiquidateBatch` closes at most 10 loans per call. |
| Oracle quorum | 2 fresh attesters | The protocol needs at least 2 of the 3 price posters to be fresh. |
| Price bounds | $0.0001 to $10,000 | Prices outside this range are refused. |

GNOT is held by the realm itself. The design document's invariant INV-2 says the realm's GNOT balance always equals the sum of trove collateral, Stability Pool gains, claimable surpluses and dust. No person holds the keys to this GNOT. It can only leave through the realm's own functions.

## 3.2 How good is GNOT as collateral?

Lukka's reserve test asks about composition, quality, liquidity and custody. Custody is strong: the collateral sits in an on-chain realm with no admin. Quality and liquidity are weak, and we will not pretend otherwise.

![GNOT daily price on Kraken](charts/gnot-price.svg)

The facts, from Kraken's daily GNOT/USD candles (September 16 to December 27, 2026, 103 days) and CoinGecko's GNOT page (read December 27):

| Measure | Value |
|---|---|
| Price on December 27 (Kraken close, partial day) | $0.02659 |
| All-time high | $0.13333 intraday, September 23 |
| Lowest price | $0.01895 intraday, December 24 |
| Fall from the highest close ($0.09292) to the lowest low | 79.6% |
| Daily price swings, excluding listing day | 8.55% standard deviation, about 163% a year |
| Worst one-day fall, open to low | 43.1% (December 24) |
| Worst one-day fall, close to close | 32.7% (December 24) |
| Worst fall within 7 days, from a close to a later low | 54.2% (from December 17) |
| Worst fall within 30 days | 61.9% (from November 25) |
| Market value | $9.50M (CoinGecko) |
| Circulating supply | 362.186M GNOT of 1.333B total |
| 24-hour trading volume | $1.07M, of which 98.7% is on HTX |
| Kraken's median daily volume, last 30 days | about $9,500 |

Three things stand out.

First, GNOT is extremely volatile. Its daily swings are several times larger than bitcoin's. For a collateral asset, that means the cushion above the debt can disappear in a day.

Second, almost all reported volume sits on one exchange. Kraken, KuCoin and MEXC together traded about $14,000 in CoinGecko's 24-hour snapshot. Reported volume is not the same as depth. When someone actually tried to sell, the price fell fast (Section 7.4).

Third, the price has fallen steadily since listing. A protocol that borrows dollars against GNOT is a bet that GNOT holders want dollars without selling, and the falling price shows why they might. It also shows why loan sizes must start small.

## 3.3 External dependencies

ARK asks what outside parties a stablecoin depends on. For IMD:

| Dependency | What happens if it fails |
|---|---|
| The Imara price feed (three team keys) | If it stops, every price-dependent action freezes. If two keys are compromised, the price can be set to anything inside the bounds. See Pillar 4. |
| Price sources used by the posters (CoinGecko, Kraken, CoinMarketCap) | The posting bot needs two sources within 3% of each other. If they split, it refuses to post and the feed goes stale. |
| gno.land itself | On December 25, 2026 gno.land's GovDAO halted GNOT transfers and froze an attacker's address after the wugnot exploit. Chain governance can stop GNOT from moving, which would stop redemptions and liquidations from paying out. |
| GnoSwap | IMD has no mainnet pool yet, so it has no market price. Without a pool, the peg loop in Pillar 2 cannot run. |

## 3.4 Who absorbs the risk (the BIS view)

BIS Paper 179 asks where the dollars come from when a stablecoin is minted and who ends up holding the risk. For a fiat coin, the answer runs through bank deposits and treasury bills. For IMD it runs entirely through GNOT. This section is our adaptation of the BIS method, not the authors' own analysis:

- **Funding source.** A new IMD is funded by locking GNOT that already exists. In BIS terms this is crypto funding, the case the paper leaves outside its scope. No bank deposit, money fund or bill changes hands.
- **Who holds the asset.** Locked GNOT moves from holders who might sell at any time to a realm that cannot sell it. While loans are open, that GNOT is off the market. Section 8 sizes this.
- **Who absorbs losses.** When loans are liquidated, Stability Pool depositors give up IMD and take GNOT, so they take on GNOT price risk. If the pool is too small, the remaining borrowers take the debt and collateral of the failed loan in proportion to their collateral. In the worst case, IMD holders are left holding a token backed by less than $1.
- **Forced selling.** The GNOT that liquidations hand to the pool is not sold by the protocol. Depositors choose when to sell. This is a key difference from MakerDAO's 2020 design, which auctioned collateral during the crash.

So IMD's growth changes the GNOT market, not dollar markets. The incidence falls on GNOT's float and on Stability Pool depositors.

# 4. Pillar 2: Peg stability and the arbitrage loop

## 4.1 The floor: redemption

If IMD trades below $1, anyone can buy it cheaply and redeem it for $1 of GNOT. The code, `redeem.gno`:

1. Read the oracle price. If it is unavailable, stop.
2. Check the system's total collateral ratio. If it is below 150%, stop: redemptions are refused.
3. Walk the troves from the lowest collateral ratio upward, skipping any below 150%, for at most 20 troves. Take debt from each until the requested amount is covered. A partial redemption must leave at least 2 IMD of net debt in the trove.
4. Burn the redeemer's IMD. Pay out $1 of GNOT per IMD at the oracle price, minus 0.5%. The 0.5% goes to Stability Pool depositors.

A worked example at GNOT = $0.02659: Ada buys 1,000 IMD on a market at $0.97 for $970. She redeems them and receives 1,000 ÷ 0.02659 × 0.995 = 37,420 GNOT, worth $995. If she can sell that GNOT without moving the price much, she makes about $25. Her buying lifts IMD's price and her redemption shrinks its supply. Both push IMD back toward $1.

The borrowers whose loans were redeemed lose nothing. Their debt and their GNOT both fall by the same dollar value. They do lose their position, which is why borrowers who keep a higher collateral ratio are redeemed last.

So the floor is about **$0.995, minus the cost of selling the GNOT**. On a market as thin as GNOT's, a large redemption could cost several percent in slippage, so the practical floor for a big redemption is lower than $0.995.

**When the floor disappears.** Redemptions stop if the oracle is down, or if the whole system's collateral ratio falls below 150%. This second rule is stricter than Liquity's original design, which kept redemptions open until the system fell below its 110% minimum. In Imara, the floor goes away exactly when the system is under stress. That is a design choice worth revisiting in a future version.

## 4.2 The ceiling: borrowing

If IMD trades above $1, GNOT holders can open loans, mint IMD and sell it. Each IMD costs them a 0.5% fee. The arbitrage pays once IMD trades above about $1.005, plus whatever return the borrower wants for tying up GNOT. When IMD later falls back, they buy it cheaply and repay.

There is also a hard ceiling. A borrower can lock $1.50 of GNOT per IMD, sell the IMD and walk away from the loan. That makes sense once IMD trades above about $1.51. So IMD can never sustainably trade above roughly $1.51, but between $1.005 and $1.51 nothing forces it down except borrowers' willingness to borrow.

This soft ceiling is real. Liquity's LUSD traded at $1.02 and its successor BOLD at $1.01 on December 27, 2026 (DeFiLlama). Both use the same redemption floor and neither has a fast way to mint at $1. Imara does not have a peg stability module, the tool DAI uses to swap USDC one to one, because no trusted dollar asset exists on gno.land yet.

## 4.3 The loop in one picture

| IMD price | Who acts | What they do | Effect |
|---|---|---|---|
| Below about $0.995 | Redeemers | Buy IMD, redeem for GNOT, sell GNOT | Supply falls, price rises |
| Below $1 | Borrowers | Buy cheap IMD to repay loans | Supply falls, price rises |
| $0.995 to $1.005 | Nobody needs to | | Stable band |
| Above about $1.005 | Borrowers | Mint IMD and sell it | Supply rises, price falls |
| Above about $1.51 | Anyone with GNOT | Mint at 150%, sell, abandon the loan | Hard cap |

## 4.4 What the loop needs that does not exist yet

- **A market.** IMD has no mainnet GnoSwap pool. Without one, "IMD's price" has no meaning. Seeding a pool was estimated at roughly 160 to 185 more GNOT than the team holds.
- **A live price feed.** The feed has been off since December 26. While it is off, nobody can open loans, borrow, withdraw, redeem or liquidate. Repaying, closing, adding collateral, Stability Pool deposits and savings still work.
- **GNOT liquidity.** Redeemers need to sell GNOT. Section 7.4 shows how little selling the market absorbed on December 24.

# 5. Pillar 3: Value accrual and who captures it

![Fee flows in Imara](charts/fee-flows.svg)

## 5.1 Where the money comes from

Imara has three sources of value, all set in the code:

| Source | Who pays | Who receives | In what |
|---|---|---|---|
| Borrow fee, 0.5% once | Borrowers | Savings vault (sIMD holders) | IMD |
| Redemption fee, 0.5% | Redeemers | Stability Pool depositors | GNOT |
| Liquidation discount | Borrowers whose loans fall below 150% | Stability Pool depositors | GNOT |
| Liquidator bonus, 0.5% of collateral plus 0.5 IMD | Borrowers being liquidated | The liquidator | GNOT and IMD |

There is no ongoing interest, no reserve yield and no funding rate. Imara earns only when people borrow, redeem or get liquidated.

## 5.2 What savers earn

Savers earn the borrow fee and nothing else. If new borrowing over a year is B and savings deposits are S, the savings yield is roughly 0.005 × B ÷ S. Some examples:

| New IMD borrowed in a year | IMD in savings | Approximate savings yield |
|---|---|---|
| $100,000 | $100,000 | 0.5% |
| $100,000 | $25,000 | 2.0% |
| $500,000 | $50,000 | 5.0% |

This is honest but modest. It also depends on new borrowing: a fee charged once does not repeat while a loan stays open. The code labels the savings rate "realised, not a promise", and the share price can never fall (invariant INV-5).

## 5.3 What Stability Pool depositors earn

When the pool absorbs a loan that fell just below 150%, depositors burn $1 of IMD and receive up to $1.4925 of GNOT (150% less the 0.5% bonus). That is a gain of up to 49% on the IMD used, before any further move in GNOT's price. They also collect redemption fees. They carry the risk that GNOT keeps falling after they receive it, and in a large gap they can lose (Section 7).

## 5.4 What the team earns: nothing, today

The mainnet code sends no fee to the team. There is no treasury, no protocol fee and no governance token. The team's only role is running the price feed, and that costs money.

**Cost of the price feed.** Each poster sends a `Submit` transaction with a gas fee of 3,750 ugnot (`scripts/attester/mainnet_plan.py`), on a schedule of about three posts an hour. That caps out at 0.27 GNOT a day per poster. The posters' real balances fell by about 0.15 GNOT a day each. At $0.0266 per GNOT, three posters cost about $0.012 a day, or about $4.40 a year. The cost of the price feed is the team's time and the security of three keys, not gas.

**The team's decision on fees.** The team has decided that a future version will split fees: most will keep going to Earn depositors, and a slice will go to an Imara Labs treasury. The size of the slice is not decided. The current mainnet code cannot do this, because its fees are constants with no admin. It needs a new version of the protocol (Section 6.3).

## 5.5 Compared with others

| Protocol | Revenue model | Who captures it |
|---|---|---|
| Imara (today) | One-time borrow fee, redemption fee, liquidation discount | Savers, Stability Pool depositors, liquidators. Team: nothing. |
| Liquity V1 (LUSD) | One-time borrow fee and redemption fee | LQTY stakers (a separate token). No team fee. |
| Liquity V2 (BOLD) | Ongoing interest set by each borrower | Mostly Stability Pool depositors, partly protocol-owned liquidity. DeFiLlama: $2.77M fees and $469k revenue over the last year. |
| Sky (DAI, USDS) | Stability fees on loans, reserve yield, lending to "agents" | Savers through DSR and SSR, and the protocol's surplus, governed by SKY holders. |

# 6. Pillar 4: Governance and upgradeability

## 6.1 Who controls the protocol today

| Control | Who holds it today | Source |
|---|---|---|
| Collateral ratio, fees, limits | Nobody. They are constants. | `params.gno`: "the live instance has no admin and no setter" |
| Pause or emergency stop | Nobody. There is no pause function. | No such function in `gno/r/imara/mainnet/` |
| Minting IMD without collateral | Nobody. Only `OpenTrove` and `Borrow` mint. | `trove.gno`, INV-4 |
| Moving locked GNOT | Nobody. Only the realm's own functions send GNOT. | `custody.gno` |
| The GNOT price | Any 2 of 3 fixed team keys | `oracle/config.gno` |
| Upgrading the code | Nobody. gno.land package paths are immutable. A fix means a new path. | gno.land rules |
| Halting GNOT transfers or freezing addresses | gno.land's GovDAO, at chain level | Used on December 25, 2026 |

The team does not hold admin keys over the protocol. Its only power is the price feed, and that power is large: whoever controls two of the three keys controls every price-dependent action in Imara.

## 6.2 The price feed in detail

The oracle realm (`gno/r/imara/oracle/oracle.gno`) is small and strict:

- Exactly three poster addresses, written into the code. They cannot be changed or rotated.
- A post is accepted only from one of those addresses, only for GNOT/USD, and only between $0.0001 and $10,000.
- A post counts as fresh for 900 blocks, about an hour at the block time the code assumes.
- With three fresh posts, the protocol uses the middle one. With two, the midpoint. With fewer than two, the price is unavailable and the protocol freezes.
- There is no admin price setter and no stored price history.

The posting bot (`scripts/attester/bot.py`) reads CoinGecko, Kraken and CoinMarketCap, drops any source more than 3% from the median, and refuses to post unless at least two sources agree. All three posters run the same bot and are run by the team, so the 2-of-3 rule protects against one key failing, not against the team.

**What could go wrong.** If two keys were stolen, the thief could post a very high price, borrow almost all IMD a loan's collateral allows against a tiny amount of GNOT, and sell it. Or they could post a very low price and liquidate every loan into the Stability Pool. The code has no limit on how far one post can move the price, other than the wide $0.0001 to $10,000 bounds.

**Why it fails closed.** If the posts stop, nothing that needs a price can run. Nobody can borrow against a stale price, which is good. But nobody can liquidate either, so a fall that happens while the feed is off lands all at once when it resumes. Section 7.3 measures this.

**Why not just build our own oracle, like Clarion?** Imara's price feed already is its own oracle, separate from Clarion. The code is the easy part. What makes an oracle trusted is who runs the posters, the way a referee is trusted because they play for neither team. Today all three posters are the team, so users have to trust the team. Recruiting independent operators, paying them and handling disputes between them is the hard part. That is why the team chose outside posters first and an outside oracle later.

**The team's decision on the price feed.** Keep the three team posters for now. Add outside posters, such as known gno.land builders or validators, once Imara is more established. Move to an outside oracle once a solid one runs on gno.land. Each step needs a new oracle version, because the poster list is fixed in the code.

## 6.3 How the protocol changes

gno.land packages cannot be edited once deployed. Imara's parameters are constants, so even the team cannot change them. Any change, from a fee split to a borrowing cap to new posters, means deploying a new version at a new path and asking users to move to it. Old loans stay in the old version until their owners close them.

This makes Imara very predictable: what you see in the code is what you get. It also makes fixing a bug slow. After the wugnot exploit, gno.land disabled new package deployments until the chain is upgraded, so today no new Imara version could be deployed at all.

**The team's decision on controls.** The team has decided that controls stay with the team for now, and that once Imara is established they will move to a multisig with outside signers. Note that the current mainnet version has no parameter keys at all, so this decision applies to the next version: who may change its parameters, and who may pause it.

**The team's decision on a governance token.** A governance token is possible later, once IMD has users and an outside audit. Nothing is promised. There is no Imara token today and none is being sold.

# 7. Pillar 5: Stress tests

## 7.1 Method

Imara's mainnet holds no loans yet, so we built hypothetical loan books and ran them through real GNOT prices with the exact rules from the mainnet code: liquidation below 150%, the 0.5% bonus, the Stability Pool absorbing debt first, leftovers spread over the remaining loans by collateral, no recovery mode, and the rule that the last loan cannot be liquidated if the pool cannot cover it. The simulation is in `sim/stress.py` and every run is seeded, so anyone can repeat it.

**Three loan books, each 500 loans and $100,000 of IMD:**

| Book | Collateral ratios | Median ratio |
|---|---|---|
| Tight | Spread evenly from 150% to 200% | about 175% |
| Typical | 150% plus a random cushion averaging 100 points | about 220% |
| Cautious | 150% plus a random cushion averaging 200 points | about 290% |

**Stability Pool sizes:** none, 25% and 50% of the IMD supply.

**What we count:**

- **Loans that end short:** loans whose GNOT, after the 0.5% bonus, is worth less than their debt at the moment they are liquidated. Their shortfall is a loss for Stability Pool depositors, or for the other borrowers if the pool is empty.
- **System backing:** the remaining loans' total GNOT value divided by their total debt. Below 100%, IMD is not fully backed.

One rule makes everything else easy to read: **a loan at collateral ratio c is worth less than its debt once GNOT falls by more than 1 − 1/c before it is liquidated.**

| Fall before liquidation | Collateral ratio needed to stay covered |
|---|---|
| 20% | 125% |
| 30% | 142.9% |
| 33.3% | 150% |
| 40% | 166.7% |
| 50% | 200% |
| 60% | 250% |

## 7.2 Sudden drops with no chance to liquidate

![Loans ending short versus size of drop](charts/gap-shocks.svg)

These tests assume GNOT falls in one jump, then liquidations run at the new price.

**Loans that end short, out of 500 (Stability Pool = 50% of debt):**

| Drop | Tight | Typical | Cautious |
|---|---|---|---|
| 10% | 0 | 0 | 0 |
| 20% | 0 | 0 | 0 |
| 30% | 0 | 0 | 0 |
| 33.3% | 9 | 6 | 3 |
| 40% | 194 | 82 | 44 |
| 50% | 499 | 223 | 121 |
| 60% | 499 | 340 | 223 |

**Shortfall per $100,000 of IMD and what happens after (Stability Pool = 50%):**

| Drop | Book | Shortfall | Loans liquidated | System backing after | Redemptions |
|---|---|---|---|---|---|
| 40% | Tight | $1,997 | 99.8% | 109.5% | Blocked |
| 40% | Typical | $938 | 67.8% | 190.5% | Open |
| 40% | Cautious | $458 | 44.0% | 278.6% | Open |
| 50% | Typical | $6,064 | 86.4% | 158.1% | Open |
| 60% | Typical | $16,362 | 99.8% | 124.5% | Blocked |
| 60% | Cautious | $9,567 | 71.8% | 194.1% | Open |

Three lessons:

1. **Up to a one-third drop, nothing ends short.** Liquidations at the new price still recover more than the debt.
2. **Past one-third, losses grow fast for tight books.** A book full of 150% to 200% loans loses almost everyone at 40%.
3. **Without a Stability Pool, liquidations cascade.** With no pool, each liquidated loan's debt is spread over the others, which pushes more of them below 150%. In the tight book with no pool, a 20% drop liquidates 99.8% of loans in a chain, until one loan holds everything. Nobody loses money at that moment, but almost every borrower loses their position. A well-funded Stability Pool is what stops the cascade: with the pool at 50%, the same 20% drop liquidates the loans below 150% and stops there for the typical and cautious books.

## 7.3 Replaying December 24, 2026

![GNOT hourly price on Dec 24](charts/dec24-hourly.svg)

On December 24, an attacker who had drained 1 million GNOT from gno.land's wugnot contract sold about 1.19 million GNOT on MEXC between 20:17 and 21:28 UTC for about $26,000. On Kraken, GNOT went from a 19:00 close of $0.02907 to a low of $0.01895 in the 20:00 hour, a fall of 34.8%. The hour closed at $0.02124, 26.9% down.

We replayed the hourly prices from the start of December 24 with loans opened at the previous close, in three ways:

| How the price feed behaves | Tight book, no pool | Typical book, no pool | Typical book, 50% pool | Cautious book, 50% pool |
|---|---|---|---|---|
| Live, posting hourly closes | 0 loans short | 0 loans short | 0 loans short | 0 loans short |
| Frozen from 19:00 to 23:00, then resumes | 0 short, but 87 loans underwater at the worst minute | 0 short, 28 underwater at the worst minute | 0 short, 22 underwater at the worst minute | 0 short, 11 underwater at the worst minute |
| Posting Kraken's wick low | 51 short, $1,713 shortfall | 3 short, $1 | 2 short, $1 | 3 short, $1 |

With a live feed, Imara would have come through the worst day in GNOT's history without a single loan ending short. That is because the posters use a three-source median and post three times an hour, so the protocol sees close to the hourly close, not one exchange's momentary low. The wick row shows how much that matters: if a poster had reported Kraken's lowest trade, a tight book would have lost $1,713 per $100,000.

## 7.4 The feed-off scenario, which Imara actually lived

The planned shutdown of the price feed was December 22, later moved to December 26. Suppose borrowers had opened loans at the December 21 close of $0.03715 and the feed had been off until the first hour of December 25, when GNOT stood at $0.02196. That is a 40.9% fall that liquidations could not act on.

| Book | Stability Pool | Loans that end short | Shortfall per $100k | Loans liquidated | Backing after |
|---|---|---|---|---|---|
| Tight | none | 322 (64%) | $4,184 | 99.8% | 100.1% |
| Tight | 50% | 225 (45%) | $2,593 | 99.8% | 107.9% |
| Typical | none | 97 (19%) | $1,300 | 99.8% | 142.9% |
| Typical | 50% | 88 (18%) | $1,192 | 69.6% | 187.7% |
| Cautious | none | 51 (10%) | $612 | 53.8% | 203.6% |
| Cautious | 50% | 50 (10%) | $592 | 45.2% | 279.2% |

This is the most important result in the paper. **Imara's safety depends on the price feed running through crashes.** A frozen feed protects borrowers from a bad price, but it also stops liquidations, so the whole fall arrives at once. On real GNOT data, a four-day freeze would have left 10% to 64% of loans short.

## 7.5 The whole history, from the September 23 peak

We also ran each book through every day from GNOT's September 23 peak to December 27, liquidating once a day at the close. This is harsh: real posters post 72 times a day, and real borrowers add collateral when prices fall. Our books do neither, and no new Stability Pool deposits arrive.

The result: GNOT fell 76% from that close to the December 24 close. With every loan left alone, liquidations pushed debt onto fewer and fewer loans until one loan held it all, and once that last loan fell under water nothing could liquidate it. At the end, system backing was 46.6% for the tight book without a pool, 85.6% for the typical book with a 50% pool, and 130.9% for the cautious book with a 50% pool.

The lesson is not that Imara fails slowly. It is that a single-collateral system can only survive a 76% fall if borrowers keep adding collateral or closing loans, and if the Stability Pool keeps being refilled. Liquity survived its May 19, 2021 crash (ETH from about $3,400 to about $1,800, about 310 troves liquidated and 93.5M LUSD of debt offset, with every liquidated debt covered) because its Stability Pool was large and its borrowers active. Imara needs both.

## 7.6 A run on IMD

A run means many IMD holders want out at once. In Imara, a holder has two exits:

1. **Redeem.** Swap IMD for $1 of GNOT. Redemptions take collateral and debt out in equal dollar amounts from the riskiest loans, so as long as the system is above 100%, each redemption leaves the remaining IMD better backed, not worse. Early redeemers do not take more than their share. This is the opposite of a bank run.
2. **Sell on a market.** Today there is no market, so this exit does not exist.

The weak point is the rule that blocks redemptions when the system falls below 150%. In our 40% drop test with a tight book, system backing fell to 109.5%, still above 100%, but redemptions were blocked. At exactly the moment holders want out, the redemption exit closes and only the market exit remains.

## 7.7 A liquidity crunch on GNOT

Redeemers and Stability Pool depositors both receive GNOT, and at some point most of them will sell it. December 24 measured what the market can take. About $26,000 of selling coincided with a fall of 26.9% (to the hourly close) or 34.8% (to the low) on Kraken. Taken at face value:

| Model | Dollar amount of selling that moves GNOT 10% |
|---|---|
| Price moves in step with selling | about $7,500 to $9,700 |
| Price moves with the square root of selling (a common market-impact rule) | about $2,100 to $3,600 |

These are rough. The sale happened on Christmas Eve, during a halt of on-chain transfers and in the middle of an exploit, so normal days are likely deeper. But this is the best real measurement available, and it says GNOT can absorb a few thousand to around ten thousand dollars of selling per hour without a large move.

# 8. Size limits and the effect on GNOT

## 8.1 How big can IMD safely get?

In our severe-drop tests, the Stability Pool ends up holding GNOT worth between 24% and 64% of all IMD. If depositors sell even a third of that within a day, a $100,000 IMD supply puts roughly $8,000 to $21,000 of GNOT on the market at the worst possible moment. On December 24's evidence, that alone could move GNOT 10% to 25% and trigger more liquidations.

Working backwards from a limit of about a 10% extra price move, with the measured depth of $2,000 to $10,000:

The factor of 6 comes from the tests: roughly half of all IMD comes back as GNOT in a severe drop, and we assume a third of that is sold within a day, so about one-sixth of the IMD supply hits the market.

> **Borrowing cap ≈ 6 × the dollar amount of selling that moves GNOT by 10%.**

On today's evidence, that gives a cap of roughly **$12,000 to $60,000 of IMD**. The team has decided to set a borrowing cap tied to GNOT's trading depth, using this method, and to raise it as trading grows. The exact starting number is the team's to set within that range. The current mainnet code has no cap, so this needs a new version.

The cap should be measured again regularly, from real trades, and it should rise as GNOT's liquidity improves, especially once an IMD pool exists on GnoSwap and once GNOT trades more on decentralised markets.

## 8.2 How much GNOT gets locked

![GNOT locked versus IMD supply](charts/gnot-locked.svg)

Every IMD locks at least $1.50 of GNOT. At an average collateral ratio of 250% and GNOT at $0.02659:

| IMD in circulation | GNOT locked | Share of circulating supply |
|---|---|---|
| $10,000 | 0.94M | 0.26% |
| $50,000 | 4.70M | 1.30% |
| $100,000 | 9.40M | 2.60% |
| $250,000 | 23.5M | 6.49% |
| $500,000 | 47.0M | 12.98% |
| $1,000,000 | 94.0M | 25.96% |

Locked GNOT is GNOT that holders chose not to sell. It reduces the float, which supports GNOT's price while loans are open. It also gives GNOT holders something useful to do with their tokens: borrow dollars for a payment or a purchase without selling.

The flip side is that locked GNOT comes back to the market in liquidations, and it comes back when prices are already falling. That is why the cap in Section 8.1 matters more than the lock-up number.

# 9. Risk register

We combine Harvey's risk taxonomy with Lukka's risk stack and rate each risk for IMD today.

| Risk | What it means for IMD | Today | What reduces it |
|---|---|---|---|
| Oracle control | 2 of 3 team keys set every price | High | Outside posters, then an outside oracle (decided) |
| Feed outage | Feed off means no liquidations, so crashes arrive at once | High (feed off now) | Funded, monitored posting with backups |
| Collateral volatility | GNOT moves about 163% a year, with one-day gaps up to 43% | High | Cap, higher borrower ratios, more collateral types |
| Market liquidity | No IMD pool. Thin GNOT depth. | High | GnoSwap pool, borrowing cap |
| Smart contract | Unaudited. Internal tests and a safety review only. | Medium | Outside audit before growth |
| Chain governance | GovDAO can halt transfers and freeze addresses, and did | Medium | Outside our control. Disclose it. |
| Upgrade friction | Fixes need a new path. Deploys disabled since December 25. | Medium | Plan versions, migration tooling |
| Redemption block | Redemptions stop when the system is below 150% | Medium | Revisit the rule in the next version |
| Custody and issuer | No admin, no issuer, no custodian | Low | Keep it that way |
| Governance capture | No governance today | Low now | Multisig with outside signers when added (decided) |
| Macro and systemic | Too small to matter to banks or bond markets | Very low | Not applicable at this size |
| Legal and regulatory | Not a regulated payment stablecoin. Not a cash equivalent under the proposed FASB test. | Unclear | Clear disclosures. No promises of yield or redemption in cash. |

# 10. Comparison with other crypto-backed dollars

| | IMD | DAI / USDS | LUSD (Liquity V1) | BOLD (Liquity V2) | SILK (Shade) | UST (Terra) |
|---|---|---|---|---|---|---|
| Design | Single collateral (GNOT) | Multi-collateral plus USDC module and real-world assets | Single collateral (ETH) | ETH and staked ETH | Basket-pegged, multi-asset | Algorithmic |
| Supply, Dec 27, 2026 | 0 | $3.65B DAI, $4.75B USDS | $23.0M | $19.4M | DeFiLlama lists it as ended on Sep 1, 2026 | Collapsed May 2022 |
| Price, Dec 27, 2026 | No market yet | $1.000 / $0.9997 | $1.02 | $1.01 | | |
| Minimum ratio | 150% | Varies by collateral | 110%, recovery mode under 150% system ratio | Varies by collateral | | None |
| Peg floor | Redemption at $1 less 0.5% | USDC swap module | Redemption | Redemption | | Mint and burn against LUNA |
| Who controls parameters | Nobody (constants) | SKY holders, with two delegates holding over 75% of delegated votes (ARK) | Nobody (immutable) | Nobody for core rules | | |
| Oracle | 3 team keys, 2 needed | Maker oracle network | Chainlink, Tellor fallback | Chainlink | | |
| Worst event | None yet | Black Thursday, March 12, 2020: ETH fell over 40%, zero-bid auctions, about 5.67M DAI shortfall | May 19, 2021: about 310 troves liquidated, all debt covered | | | About $40B to $50B lost |

What Imara takes from each:

- **From MakerDAO's Black Thursday:** never rely on auctions in a crash. Imara's Stability Pool takes collateral at a fixed rule with no bidding. MakerDAO's failure came from congestion, slow oracles and keepers that could not get transactions in. Imara's feed must keep running through a crash.
- **From Liquity:** immutability and redemptions work, and a large Stability Pool is what carries the system through a crash. Liquity also shows the soft ceiling: LUSD trades above $1.
- **From SILK:** a stablecoin on a small chain lives or dies with that chain's liquidity. Size limits are not optional.
- **From UST:** never mint without collateral, and never pay yield the system does not earn. Imara does neither.

# 11. Decisions the team has made

| Question | Decision | Needs a new version? |
|---|---|---|
| Governance token | Possibly later, once IMD has users and an outside audit. Nothing promised. | Separate project |
| Where fees go | Split: most to Earn depositors, a slice to an Imara Labs treasury. Size not decided. | Yes |
| Who holds the controls | Team now. A multisig with outside signers once established. | Yes (today's version has no controls) |
| Price feed | Three team posters now. Outside posters later. An outside oracle once a solid one runs on gno.land. | Yes, for each step |
| Borrowing cap | Tied to GNOT trading depth, using Section 8.1's method | Yes |
| Next collateral | ATOM first, through the AtomOne link to gno.land once it opens. USDC once a bridge for it exists. No dates. | Yes |

**What ATOM needs before it can back loans.** ATOM gets its own price feed, enough ATOM trading on gno.land for liquidations and redemptions to work, and stricter limits than GNOT until it has a track record: a higher minimum ratio and its own, smaller borrowing cap. Adding a second collateral means a new protocol version with separate rules per collateral, as DAI and Liquity V2 have. A bridged dollar like USDC would be the safest collateral of all, and would make a USDC swap module possible, the tool that holds DAI's peg. It waits on a bridge.

Two further questions this analysis raises for the next version:

1. **Keep redemptions open below a 150% system ratio?** Liquity kept them open until its 110% minimum. Keeping the floor alive during stress protects IMD holders.
2. **Raise the minimum ratio, or add a recovery mode?** GNOT's worst one-day close-to-close fall, 32.7%, almost exactly matches the 33.3% cushion a 150% loan has. A higher minimum or a system-wide safety mode would add margin.

# 12. Method, data and sources

**Code.** All parameters come from `DrApkFile/Imara` at commit `46a939c`, mainly `gno/r/imara/mainnet/params.gno`, `trove.gno`, `redeem.gno`, `liquidate.gno`, `redistribute.gno`, `sp.gno`, `savings.gno`, `oracle.gno` and `gno/r/imara/oracle/oracle.gno`, `config.gno`. The mainnet state (0 troves, 0 IMD, frozen) was read from the realm's rendered page on gno.land on December 27, 2026.

**Prices.** Kraken's public OHLC API, pair GNOT/USD: daily candles from September 16 to December 27, 2026, and hourly candles from December 23 to December 26, 2026. Saved in `data/`. CoinGecko's GNOT page for supply, market value and venue volumes, read December 27, 2026.

**Other stablecoins.** DeFiLlama's stablecoin pages and API for DAI, USDS, LUSD, BOLD and SILK, and its Liquity V2 page, read December 27, 2026. Token Terminal and Dune were not used in this version. None of these tools cover gno.land, so every Imara figure comes from the chain or the code.

**Events.** The December 24 exploit and halt: NewTendermint's statement as reported by PrimeXBT. MakerDAO's Black Thursday: ARK Part One and The Block. Liquity's May 2021 stress test: Liquity's own post-mortem.

**Frameworks.** ARK Invest, "A Guide To Stablecoins" (Part Three read in full on ARK's site; Part One read through republications; Parts Two and Four not read in full). BIS Papers No 179, "Stablecoin 101: a sectoral analysis across regulatory regimes" (about 80% read). Duke University, "Understanding Stablecoins", Campbell R. Harvey (syllabus and module outlines; lectures not watched). Lukka, "The Institutional Guide to Stablecoins" (read in full).

**Simulation.** `sim/stress.py` and `sim/results.json`. The loan books are hypothetical and say so. Every run is seeded and repeatable.

**What this paper is not.** It is not an audit, financial advice or a promise of any yield, price or redemption in cash. Imara is unaudited software. Read the code before you use it.

# Appendix A: Glossary

- **Trove:** one address's loan. It holds GNOT and owes IMD.
- **Collateral ratio:** the dollar value of a trove's GNOT divided by its IMD debt.
- **Liquidation:** closing a trove that fell below 150%. Its debt is cancelled and its GNOT moves to the Stability Pool, the liquidator and, if needed, the other troves.
- **Redistribution:** when the Stability Pool is too small, the leftover debt and GNOT of a liquidated trove are shared among the other troves in proportion to their GNOT.
- **Redemption:** swapping IMD for $1 of GNOT, less 0.5%, taken from the riskiest troves.
- **Stability Pool:** IMD deposited to absorb liquidated debt in return for GNOT.
- **sIMD:** shares in the savings vault, which receives the borrow fee.
- **Price poster (attester):** one of three team keys that post the GNOT price.
- **System backing (total collateral ratio):** all troves' GNOT value divided by all IMD debt.
