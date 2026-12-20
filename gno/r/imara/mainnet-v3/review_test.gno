package imara

import (
	"chain"
	"testing"

	"gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/oracle/v2"
)

// Safety review 2026-12-20. Each test names the finding it covers.

func underwaterTroveWithTwoDepositors(cur realm) {
	fixture(cross(cur))
	testing.SetRealm(testing.NewUserRealm(alice))
	fundNative(10000000000)
	OpenTrove(cross(cur), 1000000000)
	testing.SetOriginSend(chain.Coins{})
	Transfer(cross(cur), carol, 50000000)
	DepositSP(cross(cur), 50000000)
	testing.SetRealm(testing.NewUserRealm(carol))
	DepositSP(cross(cur), 50000000)
	testing.SetRealm(testing.NewUserRealm(bob))
	fundNative(40000000)
	OpenTrove(cross(cur), 20000000)
	testing.SetOriginSend(chain.Coins{})
	// GNOT falls 60%: bob's 40 GNOT ($16) backs 20.6 IMD of debt.
	priceSource = testFeed{40000000, true}
}

// SP-1: a depositor could leave the pool just before an underwater
// liquidation and push the whole loss onto the depositors who stayed.
func TestReview_SP1_withdrawal_waits_while_a_trove_is_liquidatable(cur realm, t *testing.T) {
	underwaterTroveWithTwoDepositors(cross(cur))
	testing.SetRealm(testing.NewUserRealm(carol))
	expect(t, ErrPendingLiquidation, func() { WithdrawSP(cross(cur), 50000000) })
	testing.SetRealm(testing.NewUserRealm(bob))
	Liquidate(cross(cur), bob)
	testing.SetRealm(testing.NewUserRealm(carol))
	share := SPDepositOf(carol)
	if share >= 50000000 || SPDepositOf(alice) != share {
		t.Fatal("both depositors must share the loss equally")
	}
	if WithdrawSP(cross(cur), 50000000) != share {
		t.Fatal("withdrawal after the liquidation")
	}
	assertCustody(t)
}

// SP-1: the guard never locks deposits when the price is unavailable or
// when the only unsafe trove cannot be liquidated yet.
func TestReview_SP1_guard_does_not_lock_deposits_when_frozen_or_unliquidatable(cur realm, t *testing.T) {
	underwaterTroveWithTwoDepositors(cross(cur))
	priceSource = testFeed{40000000, false}
	testing.SetRealm(testing.NewUserRealm(carol))
	if WithdrawSP(cross(cur), 1000000) != 1000000 {
		t.Fatal("frozen price must not lock deposits")
	}

	fixture(cross(cur))
	testing.SetRealm(testing.NewUserRealm(alice))
	fundNative(40000000)
	OpenTrove(cross(cur), 20000000)
	testing.SetOriginSend(chain.Coins{})
	DepositSP(cross(cur), 1000000)
	priceSource = testFeed{40000000, true}
	// The only trove is unsafe but the pool cannot cover it, so nobody can
	// liquidate it; the depositor must still be able to leave.
	if WithdrawSP(cross(cur), 1000000) != 1000000 {
		t.Fatal("unliquidatable last trove must not lock deposits")
	}
}

// R-1: the main page showed the largest 64-bit number as the system ratio
// when there was no debt.
func TestReview_R1_render_shows_no_ratio_without_debt(cur realm, t *testing.T) {
	fixture(cross(cur))
	out := Render("")
	if contains(out, "18446744073709551615") {
		t.Fatal("render shows a max-uint ratio")
	}
	if !contains(out, "TCR (bps): — (no debt)") {
		t.Fatal("render must say there is no debt")
	}
}

func contains(s, sub string) bool {
	for i := 0; i+len(sub) <= len(s); i++ {
		if s[i:i+len(sub)] == sub {
			return true
		}
	}
	return false
}

// O-1, end to end: with one attester silent, two that disagree freeze
// borrowing instead of letting one of them set the price.
func TestReview_O1_disagreeing_pair_freezes_borrowing(cur realm, t *testing.T) {
	fixture(cross(cur))
	priceSource = ClarionSource{}
	testing.SetRealm(testing.NewUserRealm("g1nvjgkpzak2kuc732zehp9zs9jczc288q9lprur"))
	oracle.Submit(cross(cur), "GNOT/USD", 4000000)
	testing.SetRealm(testing.NewUserRealm("g1wtew5qxgqzt99qspldctzlk4y8mkmzv9dla677"))
	oracle.Submit(cross(cur), "GNOT/USD", 400000000)
	if _, ok, _ := OraclePrice(); ok {
		t.Fatal("a $4 post next to a $0.04 post must not give a price")
	}
	testing.SetRealm(testing.NewUserRealm(alice))
	fundNative(10000000)
	expect(t, ErrOracleUnavailable, func() { OpenTrove(cross(cur), 3000000) })
	testing.SetOriginSend(chain.Coins{})
}
