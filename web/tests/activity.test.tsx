import { afterEach, expect, it, vi } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { actionAmount, recentActivity, rememberActivity, type Activity } from "../src/activity";
import { TransactionReceipt } from "../src/TransactionReceipt";
import { config } from "../src/config";
import { store } from "../src/persistence";

const address = "g18m7y7a9kdq08k07pcv9jfa7p8s24jk4ha54yrf";
const key = "imara.activity.v1.onyx-1." + address;
function entry(id = "fixture"): Activity {
  return { id, address, instance: "demo", action: "DepositSavings", amount: "1 IMD",
    hash: "11".repeat(32), height: "1798628", state: "confirmed", message: "Confirmed",
    at: "2026-12-12T05:00:00Z", updatedAt: "2026-12-12T05:00:01Z" };
}
afterEach(() => { store(key, null); vi.unstubAllGlobals(); });
it("stores only public activity and isolates another connected address", () => {
  rememberActivity(entry());
  expect(recentActivity(address)).toEqual([entry()]);
  expect(recentActivity(config.deployer)).toEqual([]);
  expect(recentActivity(null)).toEqual([]);
  expect(JSON.stringify(recentActivity(address))).not.toMatch(/mnemonic|passphrase|privateKey/);
});
it("updates one transaction without duplicates and caps history at thirty", () => {
  for (let i = 0; i < 40; i++) rememberActivity(entry(String(i)));
  rememberActivity({ ...entry("39"), state: "failed", message: "Reverted" });
  expect(recentActivity(address)).toHaveLength(30);
  expect(recentActivity(address)[0]).toMatchObject({ id: "39", state: "failed", hash: "11".repeat(32) });
});
it("survives storage denial for the current visit", () => {
  vi.stubGlobal("localStorage", { setItem: () => { throw Error("blocked"); }, getItem: () => { throw Error("blocked"); } });
  expect(() => rememberActivity(entry())).not.toThrow();
  expect(recentActivity(address)[0].hash).toBe(entry().hash);
});
it("restores public metadata from localStorage after a module reload", async () => {
  const values = new Map<string, string>();
  vi.stubGlobal("localStorage", { getItem: (key: string) => values.get(key) ?? null,
    setItem: (key: string, value: string) => values.set(key, value), removeItem: (key: string) => values.delete(key) });
  rememberActivity(entry());
  vi.resetModules();
  const restored = await import("../src/activity");
  expect(restored.recentActivity(address)[0]).toEqual(entry());
});
it("keeps failed hashes visible with copy and Onyx explorer controls", () => {
  const html = renderToStaticMarkup(<TransactionReceipt entry={{ ...entry(), state: "failed", message: "ERR_INSUFFICIENT_IMD" }} />);
  expect(html).toContain("Deposit to Savings");
  expect(html).toContain("1 IMD");
  expect(html).toContain("ERR_INSUFFICIENT_IMD");
  expect(html).toContain(entry().hash);
  expect(html).toContain("Copy transaction hash");
  expect(html).toContain("chainId=onyx-1");
});
it("distinguishes requested IMD, native collateral and withdrawn shares", () => {
  expect(actionAmount("OpenTrove", ["3000000"], 6000000n)).toBe("6 GNOT locked · 3 IMD borrowed");
  expect(actionAmount("AddColl", [], 1000000n)).toBe("1 GNOT");
  expect(actionAmount("DepositSavings", ["1000000"], 0n)).toBe("1 IMD");
  expect(actionAmount("WithdrawSavings", ["709528"], 0n)).toBe("0.709528 sIMD");
});
