package imara

import (
	"strconv"
	"strings"

	"gno.land/p/moul/txlink/v0"
)

func u(n uint64) string         { return strconv.FormatUint(n, 10) }
func action(name string) string { return "[" + name + "](" + txlink.Call(name) + ")" }

func Render(path string) string {
	path = strings.TrimPrefix(path, ":")
	path = strings.TrimPrefix(path, "/")
	out := "# Imara\n\nTestnet only. Unaudited.\n\n"
	if InstanceKind == "demo" {
		out += "**DEMO — deployer-set price; not a market oracle.**\n\n"
	}
	price, ok, source := OraclePrice()
	if !ok {
		out += "**Frozen: price unavailable** — " + source + ".\n\n"
	}
	switch {
	case strings.HasPrefix(path, "trove/"):
		who := address(strings.TrimPrefix(path, "trove/"))
		t := GetTrove(who)
		out += "Owner: " + string(who) + "\n\nCollateral (ugnot): " + u(t.Collateral) + "; debt (micro-IMD): " + u(t.Debt) + "\n\n"
		if ok && t.Debt > 0 {
			out += "ICR (bps): " + u(icr(t.Collateral, t.Debt, price)) + "\n\n"
		}
		out += action("AddColl") + " · " + action("WithdrawColl") + " · " + action("Borrow") + " · " + action("Repay") + " · " + action("CloseTrove") + " · " + action("ClaimSurplus") + "\n\nSurplus (ugnot): " + u(SurplusOf(who))
	case strings.HasPrefix(path, "troves"):
		offset := 0
		parts := strings.Split(path, "/")
		if len(parts) == 2 {
			n, err := strconv.Atoi(parts[1])
			if err == nil && n >= 0 {
				offset = n
			}
		}
		out += "## Troves (ascending NICR)\n\n| Owner | ugnot | micro-IMD |\n|---|---:|---:|\n"
		troveIndex.IterateByOffset(offset, MaxRedeemTroves, func(key string, value any) bool {
			who := value.(address)
			t := GetTrove(who)
			out += "| [" + string(who) + "](:trove/" + string(who) + ") | " + u(t.Collateral) + " | " + u(t.Debt) + " |\n"
			return false
		})
		if offset <= troveIndex.Size()-MaxRedeemTroves {
			out += "\n[Next](:troves/" + strconv.Itoa(offset+MaxRedeemTroves) + ")"
		}
	case path == "sp":
		out += "## Stability Pool\n\nDeposits (micro-IMD): " + u(spTotal) + "; unclaimed GNOT including rounding dust (ugnot): " + u(spCollateral) + "; P: " + u(spP) + "; epoch: " + u(spEpoch) + "; scale: " + u(spScale) + "\n\n" + action("DepositSP") + " · " + action("WithdrawSP") + " · " + action("ClaimSPGains") + " · " + action("Liquidate") + " · " + action("LiquidateBatch")
	case path == "params":
		out += "MCR bps: " + u(MCRBps) + "; borrow fee bps: " + u(BorrowFeeBps) + "; redemption fee bps: " + u(RedemptionFeeBps) + "; liquidation bonus bps: " + u(LiquidatorBonusBps) + "; reserve micro-IMD: " + u(LiquidationReserve) + "; minimum net debt: " + u(MinNetDebt) + ".\n\nRedemption limit: 20; batch liquidation limit: 10; quorum: 3; demo freshness: 900 blocks.\n\nP0: liquidation requires full SP coverage. Reserve is burned on liquidation pending PRD clarification (Q1); liquidator receives the GNOT bonus. Live oracle has no admin setter."
	default:
		out += "Total collateral (ugnot): " + u(totalCollateral) + "; debt (micro-IMD): " + u(totalDebt) + "; troves: " + strconv.Itoa(troves.Size()) + "\n\n"
		if ok {
			out += "Price (USD/GNOT, 8 decimals): " + u(price) + "; " + source + ". TCR (bps): " + u(icr(totalCollateral, totalDebt, price)) + "\n\n"
		}
		out += "SP deposits (micro-IMD): " + u(spTotal) + "; [Stability Pool](:sp).\n\nSavings fee assets (micro-IMD): " + u(BalanceOf(savingsAddress)) + "; savings rate: — (not specified).\n\n" + action("OpenTrove") + " · " + action("Redeem") + " · [Troves](:troves) · [Parameters](:params)"
	}
	if InstanceKind == "demo" {
		out += "\n\n" + action("SetDemoPrice")
	}
	return out
}
