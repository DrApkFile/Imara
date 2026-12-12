import { afterEach, expect, it, vi } from "vitest";
import {
  account,
  oracle,
  parameters,
  parseNative,
  rpc,
  waitForNextBlock,
} from "../src/chain";
import { config, readRpcURL } from "../src/config";
import {
  clearDraft,
  draftKey,
  initialInstance,
  instanceKey,
  store,
  stored,
  walletKey,
} from "../src/persistence";
import {
  forgetConnection,
  rememberConnection,
  restoreConnection,
} from "../src/wallet";

const address = "g18m7y7a9kdq08k07pcv9jfa7p8s24jk4ha54yrf";
const response = (text: string) => ({
  ok: true,
  json: async () => ({
    result: { response: { ResponseBase: { Data: btoa(text) } } },
  }),
});
const status = (height: string) => ({
  ok: true,
  json: async () => ({
    result: {
      node_info: { network: "onyx-1" },
      sync_info: { catching_up: false, latest_block_height: height },
    },
  }),
});
function fixtureFetch(fail = "") {
  return vi.fn(async (input: URL | string) => {
    const url = new URL(input);
    const expression = Buffer.from(
      (url.searchParams.get("data") ?? "").replace(/^0x/, ""),
      "hex",
    ).toString();
    if (fail && expression.includes(fail))
      return {
        ok: true,
        json: async () => ({
          result: {
            response: {
              ResponseBase: {
                Error: { message: "unavailable" },
                Log: "read unavailable",
              },
            },
          },
        }),
      };
    if (url.pathname.includes(":trove/") || url.pathname === "/api/position") return {
      ok: true, text: async () => `# Imara\nOwner: ${address}\nCollateral (ugnot): 0; debt (micro-IMD): 0\nIMD needed to close (micro-IMD): 0; owner's IMD balance (micro-IMD): 0\nSurplus (ugnot): 0`,
    };
    if (url.pathname === "/status") return status("101");
    if (expression.includes("OraclePrice"))
      return response('(100000000 uint64)\n(true bool)\n("fixture" string)');
    if ((url.searchParams.get("path") ?? "").includes("bank/balances"))
      return response('"100000000ugnot"');
    if (expression.includes("GetTrove"))
      return response("(struct{(0 uint64),(0 uint64)} realm.Trove)");
    return response("(0 uint64)");
  });
}
afterEach(() => {
  forgetConnection();
  store(instanceKey, null);
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

it("reads a funded fresh address with no trove, IMD, SP or savings as zeros", async () => {
  const fetch = fixtureFetch();
  vi.stubGlobal("fetch", fetch);
  expect(await account("demo", address)).toMatchObject({
    address,
    native: 100000000n,
    collateral: 0n,
    debt: 0n,
    balance: 0n,
    shares: 0n,
    spDeposit: 0n,
    spGain: 0n,
    surplus: 0n,
    errors: {},
  });
  expect(fetch).toHaveBeenCalledTimes(5);
});
it("keeps successful fields when savings fails and identifies its exact expression", async () => {
  vi.stubGlobal("fetch", fixtureFetch("SavingsSharesOf"));
  const value = await account("demo", address);
  expect(value.native).toBe(100000000n);
  expect(value.debt).toBe(0n);
  expect(value.balance).toBe(0n);
  expect(value.shares).toBeNull();
  expect(value.errors?.shares).toContain(
    config.realms.demo + '.SavingsSharesOf(address("' + address + '"))',
  );
});
it("publishes native balance before a non-essential field finishes", async () => {
  const normal = fixtureFetch();
  let resolve!: (value: ReturnType<typeof response>) => void;
  const pending = new Promise<ReturnType<typeof response>>((r) => {
    resolve = r;
  });
  vi.stubGlobal("fetch", (input: URL | string) => {
    const text = Buffer.from(
      new URL(input).searchParams.get("data")?.slice(2) ?? "",
      "hex",
    ).toString();
    return text.includes("SavingsSharesOf") ? pending : normal(input);
  });
  const update = vi.fn();
  const complete = account("demo", address, undefined, update);
  await vi.waitFor(() =>
    expect(
      update.mock.calls.some(
        ([value]) => value.native === 100000000n && value.shares === null,
      ),
    ).toBe(true),
  );
  resolve(response("(0 uint64)"));
  await complete;
});
it("does not fabricate zero for a malformed optional read", async () => {
  const normal = fixtureFetch();
  vi.stubGlobal("fetch", (input: URL | string) =>
    Buffer.from(new URL(input).searchParams.get("data")?.slice(2) ?? "", "hex")
      .toString()
      .includes("SavingsSharesOf")
      ? response("(true bool)")
      : normal(input),
  );
  const value = await account("demo", address);
  expect(value.shares).toBeNull();
  expect(value.errors?.shares).toContain("SavingsSharesOf");
});
it.each(["", '""', '"0ugnot"'])(
  "treats an empty native balance as zero: %s",
  (text) => expect(parseNative(text)).toBe(0n),
);
it("reads oracle health without requesting aggregate supply or totals", async () => {
  const fetch = fixtureFetch("TotalSupply");
  vi.stubGlobal("fetch", fetch);
  await expect(oracle("demo")).resolves.toEqual({
    price: 100000000n,
    available: true,
    source: "fixture",
    height: "101",
  });
  expect(fetch).toHaveBeenCalledTimes(2);
});
it("includes the params route when a successful read has an unrecognised schema", async () => {
  vi.stubGlobal("fetch", fixtureFetch());
  await expect(parameters("demo")).rejects.toThrow(
    config.realms.demo + ":params",
  );
});
it("waits until the chain is strictly past the included transaction height", async () => {
  vi.useFakeTimers();
  const fetch = vi
    .fn()
    .mockResolvedValueOnce({ ok: true, json: async () => ({ data: { latestBlockHeight: 15 } }) })
    .mockResolvedValueOnce({ ok: true, json: async () => ({ data: { latestBlockHeight: 15 } }) })
    .mockResolvedValue({ ok: true, json: async () => ({ data: { latestBlockHeight: 16 } }) });
  vi.stubGlobal("fetch", fetch);
  let done = false;
  const wait = waitForNextBlock("15").then(() => {
    done = true;
  });
  await vi.advanceTimersByTimeAsync(1999);
  expect(done).toBe(false);
  await vi.advanceTimersByTimeAsync(2001);
  await wait;
  expect(fetch).toHaveBeenCalledTimes(3);
});
it("bounds concurrent RPC requests to four while completing every read", async () => {
  let active = 0,
    peak = 0;
  vi.stubGlobal("fetch", async () => {
    active++;
    peak = Math.max(peak, active);
    await new Promise((resolve) => setTimeout(resolve, 5));
    active--;
    return status("101");
  });
  await Promise.all(
    Array.from({ length: 12 }, (_, i) => rpc("status", { id: String(i) })),
  );
  expect(peak).toBe(4);
});
it("restores only the remembered Onyx address without AddEstablish", async () => {
  rememberConnection(address);
  const AddEstablish = vi.fn(),
    GetAccount = vi.fn().mockResolvedValue({
      code: 0,
      status: "success",
      data: { address, chainId: "onyx-1", coins: "100000000ugnot" },
    });
  vi.stubGlobal("window", { adena: { AddEstablish, GetAccount } });
  expect(await restoreConnection()).toMatchObject({ address });
  expect(AddEstablish).not.toHaveBeenCalled();
  expect(GetAccount).toHaveBeenCalledOnce();
  expect(stored(walletKey)).toEqual({ connected: true, address });
});
it.each(["changed", "wrong-chain", "rejected"])(
  "clears silent restore on %s without a popup or error",
  async (mode) => {
    rememberConnection(address);
    const AddEstablish = vi.fn();
    const GetAccount =
      mode === "rejected"
        ? vi.fn().mockRejectedValue(Error("locked"))
        : vi.fn().mockResolvedValue({
            code: 0,
            status: "success",
            data: {
              address: mode === "changed" ? config.deployer : address,
              chainId: mode === "wrong-chain" ? "gnoland-1" : "onyx-1",
            },
          });
    vi.stubGlobal("window", { adena: { AddEstablish, GetAccount } });
    await expect(restoreConnection()).resolves.toBeNull();
    expect(stored(walletKey)).toBeNull();
    expect(AddEstablish).not.toHaveBeenCalled();
  },
);
it("disconnect clears the remembered flag and prevents another restore", async () => {
  rememberConnection(address);
  forgetConnection();
  const GetAccount = vi.fn();
  vi.stubGlobal("window", { adena: { GetAccount } });
  expect(await restoreConnection()).toBeNull();
  expect(GetAccount).not.toHaveBeenCalled();
});
it("URL instance wins over stored preference, with a stored fallback", () => {
  store(instanceKey, "demo");
  expect(initialInstance("")).toBe("demo");
  expect(initialInstance("?instance=live")).toBe("live");
  store(instanceKey, "live");
  expect(initialInstance("?instance=demo")).toBe("demo");
});
it("clears only the confirmed transaction's page/instance draft", () => {
  store(draftKey("borrow", "demo"), { coll: "5", borrow: "3" });
  store(draftKey("earn", "demo"), { spAmount: "1" });
  clearDraft("borrow", "demo");
  expect(stored(draftKey("borrow", "demo"))).toBeNull();
  expect(stored(draftKey("earn", "demo"))).toEqual({ spAmount: "1" });
});
it("keeps this visit working when localStorage throws", () => {
  vi.stubGlobal("localStorage", {
    getItem: () => {
      throw Error("blocked");
    },
    setItem: () => {
      throw Error("blocked");
    },
    removeItem: () => {
      throw Error("blocked");
    },
  });
  expect(stored("unavailable-fixture")).toBeNull();
  expect(() => store("blocked-fixture", { input: "5" })).not.toThrow();
  expect(stored("blocked-fixture")).toEqual({ input: "5" });
  expect(() => store("blocked-fixture", null)).not.toThrow();
});

it("uses only the fixed same-origin read endpoints while keeping wallet RPC canonical", () => {
  vi.stubGlobal("location", {
    protocol: "https:",
    origin: "https://imara-omega.vercel.app",
  });
  expect(readRpcURL("status").href).toBe(
    "https://imara-omega.vercel.app/rpc/status",
  );
  expect(readRpcURL("abci_query").pathname).toBe("/rpc/abci_query");
  expect(readRpcURL("tx").pathname).toBe("/rpc/tx");
  expect(() => readRpcURL("broadcast_tx_commit")).toThrow(
    "Unsupported RPC read",
  );
  expect(config.rpc).toBe("https://rpc.onyx.testnets.gno.land:443");
});
