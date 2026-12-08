package imara

import "chain"

func Liquidate(cur realm, who address) {
	noSend(cur)
	price := requirePrice()
	t := ownedTrove(who)
	if icr(t.Collateral, t.Debt, price) >= MCRBps {
		panic(ErrNotLiquidatable)
	}
	if spTotal < t.Debt-LiquidationReserve {
		panic(ErrSPInsufficient)
	}
	liquidateTrove(cur, who, cur.Previous().Address())
}

func liquidateTrove(cur realm, who, liquidator address) {
	t := ownedTrove(who)
	bonus := mulDiv(t.Collateral, LiquidatorBonusBps, 10000)
	net := t.Debt - LiquidationReserve
	offsetSP(net, t.Collateral-bonus)
	putTrove(who, Trove{})
	// Q1: burning avoids unbacked reserve IMD after the trove is deleted.
	burn(reserveAddress, LiquidationReserve)
	chain.Emit("trove_liquidate", "owner", string(who), "liquidator", string(liquidator), "debt_offset", u(net), "sp_collateral", u(t.Collateral-bonus), "bonus_ugnot", u(bonus), "reserve_burned", u(LiquidationReserve))
	sendGNOT(cur, liquidator, bonus)
}

func LiquidateBatch(cur realm, n int) int {
	noSend(cur)
	price := requirePrice()
	if n <= 0 {
		panic(ErrAmountZero)
	}
	if n > MaxLiquidationsPerCall {
		n = MaxLiquidationsPerCall
	}
	var owners [MaxLiquidationsPerCall]address
	count := 0
	needed := uint64(0)
	// Preflight full SP coverage before changing any trove.
	for i := 0; i < n && i < troveIndex.Size(); i++ {
		_, value := troveIndex.GetByIndex(i)
		who := value.(address)
		t := GetTrove(who)
		if icr(t.Collateral, t.Debt, price) >= MCRBps {
			break
		}
		needed = add(needed, t.Debt-LiquidationReserve)
		owners[count] = who
		count++
	}
	if count == 0 {
		panic(ErrNotLiquidatable)
	}
	if spTotal < needed {
		panic(ErrSPInsufficient)
	}
	for i := 0; i < count; i++ {
		liquidateTrove(cur, owners[i], cur.Previous().Address())
	}
	return count
}
