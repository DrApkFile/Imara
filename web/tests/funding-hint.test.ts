import { expect, test } from "vitest";
import { fundingHint } from "../src/fundingHint";

test("mainnet never points to the test GNOT faucet", () => {
  const hint = fundingHint("mainnet");
  expect(hint.faucet).toBe(false);
  expect(hint.lead).not.toMatch(/faucet|test GNOT/i);
});

test("Onyx testnet keeps the faucet hint", () => {
  expect(fundingHint("onyx")).toEqual({ lead: "Get test GNOT from the faucet.", faucet: true });
});
