import { afterEach, expect, it, vi } from "vitest";
import { account, parsePosition } from "../src/chain";
import { indexedTransaction } from "../src/indexer";
import { hashBase64 } from "../src/hash";
import positionAPI from "../api/position";
import type { IncomingMessage, ServerResponse } from "node:http";
import { realmLink } from "../src/config";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const address = "g18m7y7a9kdq08k07pcv9jfa7p8s24jk4ha54yrf";
const render = `# Imara\nOwner: ${address}\nCollateral (ugnot): 7000000; debt (micro-IMD): 3515000\nIMD needed to close (micro-IMD): 3015000; owner's IMD balance (micro-IMD): 1999999\nSurplus (ugnot): 0`;
afterEach(() => vi.unstubAllGlobals());
it("loads the serverless entry with Node's production ESM resolver", () => {
  const result = spawnSync(process.execPath, ["--experimental-strip-types", "-e", "import('./api/position.ts')"], {
    cwd: fileURLToPath(new URL("../", import.meta.url)), encoding: "utf8", timeout: 15000,
  });
  expect(result.status, result.stderr).toBe(0);
});
it("reads the positive IMD balance and shortfall inputs from the deployed render shape", () => {
  expect(parsePosition(render, address)).toEqual({ collateral: 7000000n, debt: 3515000n,
    neededToClose: 3015000n, balance: 1999999n, surplus: 0n, errors: {} });
});
it("preserves the trove when the balance field is malformed instead of inventing zero", () => {
  const data = parsePosition(render.replace("owner's IMD balance (micro-IMD): 1999999", "balance unavailable"), address);
  expect(data.collateral).toBe(7000000n);
  expect(data.balance).toBeUndefined();
  expect(data.errors?.balance).toContain("owner's IMD balance");
  expect(() => parsePosition(render, "different-owner")).toThrow("different owner");
});
it("loads the account balance even when unrelated RPC calls fail", async () => {
  vi.stubGlobal("fetch", vi.fn(async (url: URL | string) => {
    if (String(url).includes(":trove/")) return { ok: true, text: async () => render };
    return { ok: true, json: async () => ({ result: { response: { ResponseBase: { Error: "unavailable", Log: "read failed" } } } }) };
  }));
  const data = await account("demo", address);
  expect(data.balance).toBe(1999999n);
  expect(data.neededToClose).toBe(3015000n);
  expect(data.native).toBeNull();
  expect(data.errors?.native).toContain("bank/balances");
});
it("confirms an exact hash through the indexer when RPC indexing is disabled", async () => {
  const hash = "11".repeat(32);
  const fetch = vi.fn(async () => ({ ok: true, json: async () => ({ data: {
    getTransactions: [{ hash: hashBase64(hash), block_height: 123, success: true, response: { error: "", log: "" } }],
  } }) }));
  vi.stubGlobal("fetch", fetch);
  await expect(indexedTransaction(hash)).resolves.toBe("123");
  expect(fetch.mock.calls).toHaveLength(1);
});
it("rejects a different indexed hash and an unindexed transaction", async () => {
  vi.stubGlobal("fetch", async () => ({ ok: true, json: async () => ({ data: {
    getTransactions: [{ hash: "22".repeat(32), block_height: 123, success: true, response: { error: "", log: "" } }],
  } }) }));
  await expect(indexedTransaction("11".repeat(32))).rejects.toThrow("different transaction");
  vi.stubGlobal("fetch", async () => ({ ok: true, json: async () => ({ data: { getTransactions: [] } }) }));
  await expect(indexedTransaction("11".repeat(32))).rejects.toThrow("not indexed yet");
});
it.each(["POST", "GET"])("the position proxy rejects invalid input without forwarding (%s)", async (method) => {
  const fetch = vi.fn(); vi.stubGlobal("fetch", fetch);
  const res = { setHeader: vi.fn(), end: vi.fn(), statusCode: 0 };
  await positionAPI({ method, url: "/api/position?instance=mainnet&address=bad" } as IncomingMessage, res as unknown as ServerResponse);
  expect(res.statusCode).toBe(method === "POST" ? 405 : 400);
  expect(fetch).not.toHaveBeenCalled();
});
it.each(["live", "demo"] as const)("the position proxy pins the %s Onyx realm and requests raw markdown", async (instance) => {
  const seen: string[] = [];
  const fetch = vi.fn(async (input: RequestInfo | URL) => { seen.push(String(input)); return { ok: true, text: async () => render }; });
  vi.stubGlobal("fetch", fetch);
  const res = { setHeader: vi.fn(), end: vi.fn(), statusCode: 0 };
  await positionAPI({ method: "GET", url: "/api/position?instance=" + instance + "&address=" + address } as IncomingMessage, res as unknown as ServerResponse);
  expect(seen[0]).toBe(realmLink(instance) + ":trove/" + address);
  expect(res.statusCode).toBe(200);
  expect(res.end).toHaveBeenCalledWith(render);
});
