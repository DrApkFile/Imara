package imara

import (
	"strings"
	"testing"
)

func TestR4_custody_deficit_renders_warning_without_panic_or_wraparound(cur realm, t *testing.T) {
	fixture(cross(cur))
	totalCollateral = 123
	bank, assigned, dust := NativeCustody()
	if bank != 0 || assigned != 123 || dust != 0 {
		t.Fatal("deficit must not wrap into dust")
	}
	page := Render("")
	if !strings.Contains(page, "CUSTODY MISMATCH") || !strings.Contains(page, "deficit (ugnot): 123") {
		t.Fatal("missing deficit warning")
	}
	if totalCollateral != 123 {
		t.Fatal("render mutated accounting")
	}
	for _, path := range []string{":trove/invalid", ":troves/9223372036854775807", ":sp", ":savings", ":params"} {
		Render(path)
	}
}

func TestR4_unrepresentable_display_ratio_is_unavailable(cur realm, t *testing.T) {
	fixture(cross(cur))
	totalCollateral, totalDebt = maxAmount, 1
	priceSource = testFeed{OracleMaxPrice, true}
	if !strings.Contains(Render(""), "ratio outside display range") {
		t.Fatal("overflowing ratio must not panic")
	}
}
