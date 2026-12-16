import { expect, test } from "vitest";
import { instanceHelp, instanceLabel } from "../src/instanceLabel";

test("Onyx instances say they are Demo or Testnet, never Live", () => {
  expect(instanceLabel("onyx", "demo")).toBe("Demo");
  expect(instanceLabel("onyx", "live")).toBe("Testnet");
});

test("only the mainnet network is labelled Mainnet", () => {
  expect(instanceLabel("mainnet", "live")).toBe("Mainnet");
  expect(instanceHelp.Testnet).toMatch(/testnet/i);
  expect(instanceHelp.Demo).toMatch(/testnet/i);
  expect(instanceHelp.Mainnet).toMatch(/mainnet/i);
});
