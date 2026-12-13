import { describe, expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { Borrow } from "../src/pages/Borrow";
import { Earn } from "../src/pages/Earn";
import { System } from "../src/pages/System";
import type { PageProps } from "../src/pages/types";
import { config } from "../src/config";

// Isolated render fixtures. These are never used for screenshots or chain evidence.
function fixture(): PageProps {
  return {
    instance: "live",
    address: config.deployer,
    busy: false,
    connect: async () => {},
    submit: async () => {},
    changeInstance: () => {},
    state: {
      get oracle(): PageProps["state"]["oracle"] {
        return this.system;
      },
      loading: false,
      params: {
        error: null,
        data: {
          mcr: 15000n,
          borrowFee: 50n,
          redeemFee: 50n,
          reserve: 500000n,
          minDebt: 2000000n,
        },
      },
      system: {
        error: null,
        data: {
          price: 7500000n,
          available: true,
          source: "test fixture",
          height: "1",
          collateral: 0n,
          debt: 0n,
          count: 0n,
          bank: 0n,
          assigned: 0n,
          dust: 0n,
          sp: 0n,
          unallocated: 0n,
          supply: 0n,
        },
      },
      savings: {
        error: null,
        data: {
          assets: 0n,
          shares: 0n,
          offset: 1000000n,
          sharePrice: 1000000n,
          fees: 0n,
          rate: "not enough history (below 22,600 blocks); realised, not a promise",
        },
      },
      account: {
        error: null,
        data: {
          address: config.deployer,
          collateral: 0n,
          debt: 0n,
          balance: 0n,
          native: 0n,
          spDeposit: 0n,
          spGain: 0n,
          shares: 0n,
          surplus: 0n,
        },
      },
      troves: { error: null, data: [] },
      freshness: { error: null, data: null },
    },
  };
}
describe("R7 judge-facing states", () => {
  it("uses the current oracle rather than cached system totals to classify a liquidation", () => {
    const props = fixture();
    props.state.system.data!.price = 100000000n;
    Object.defineProperty(props.state, "oracle", { value: { error: null,
      data: { ...props.state.system.data!, price: 50000000n, height: "2" } } });
    props.state.troves = { error: null, data: [{ owner: config.deployer, collateral: 4000000n, debt: 2510000n }] };
    expect(renderToStaticMarkup(<System {...props} />)).toContain("Liquidate</button>");
  });
  it.each([
    [7500000n, true, "live", false], // Exactly 50 GNOT.
    [7499999n, true, "live", true],
    [3750000n, true, "live", true],
    [3750000n, false, "live", false],
    [3750000n, true, "demo", false],
  ] as const)(
    "offers Demo only above 50 GNOT on an available Live price (%s, %s, %s)",
    (price, available, instance, expected) => {
      const props = fixture();
      Object.assign(props.state.system.data!, { price, available });
      props.instance = instance;
      expect(
        renderToStaticMarkup(<Borrow {...props} />).includes("Switch to Demo"),
      ).toBe(expected);
    },
  );
  it.each([false, true])(
    "does not warn on an untouched %s trove form",
    (open) => {
      const props = fixture();
      props.state.account.data!.debt = open ? 2500000n : 0n;
      const html = renderToStaticMarkup(<Borrow {...props} />);
      expect(html).not.toContain('class="form-hint"');
      expect(html).toMatch(
        /disabled=""[^>]*>(?:Open trove|Confirm adjustment)/,
      );
    },
  );
  it.each([
    ["not enough history (below 22,600 blocks); realised, not a promise", "—"],
    ["— (rate outside display range); realised, not a promise", "—"],
    ["1.23% (realised, not a promise)", "1.23%"],
  ])("keeps the rate explanation below the value (%s)", (rate, value) => {
    const props = fixture();
    props.state.savings.data!.rate = rate;
    const html = renderToStaticMarkup(<Earn {...props} />);
    expect(html).toContain(
      "Realised annualised rate</span><strong>" + value + "</strong>",
    );
    expect(html).toContain('class="fine-print rate-note"');
  });
});
