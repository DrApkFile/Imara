import { expect, test, vi, afterEach } from "vitest";
import { mainnetIsLive, mainnetPaths, networks } from "../src/networks";
afterEach(() => vi.unstubAllGlobals());
function reader(options: { chain?: string; status?: string; missing?: number; wrongPath?: boolean } = {}) {
  return vi.fn(async (input: RequestInfo | URL) => {
    const url = new URL(String(input), "https://app.invalid");
    const raw = url.pathname.endsWith("status") ? { node_info: { network: options.chain ?? "gnoland-1" }, sync_info: { catching_up: false } } : (() => {
      const path = new TextDecoder().decode(Uint8Array.from(url.searchParams.get("data")!.slice(2).match(/../g)!, byte => parseInt(byte, 16)));
      const index = mainnetPaths.indexOf(path);
      return { response: { ResponseBase: { Data: btoa(JSON.stringify({ path: options.wrongPath ? "wrong" : path, status: index === options.missing ? "absent" : options.status ?? "live" })) } } };
    })();
    return new Response(JSON.stringify({ result: raw }));
  }) as unknown as typeof fetch;
}
test("mainnet is offered only when the correct chain and all three exact paths are live", async () => {
  expect(await mainnetIsLive(reader())).toBe(true);
  expect(networks.mainnet.chainId).toBe("gnoland-1");
  expect(networks.mainnet.rpc).toBe("https://rpc.gno.land:443");
});
test.each([0,1,2])("missing mainnet dependency %s keeps the selector hidden", async missing => {
  expect(await mainnetIsLive(reader({missing}))).toBe(false);
});
test("inert packages, another chain and a response for another path cannot enable mainnet", async () => {
  for (const options of [{status:"inert"},{chain:"onyx-1"},{wrongPath:true}]) expect(await mainnetIsLive(reader(options))).toBe(false);
});
test("unreachable mainnet hides the selector without changing the current Onyx configuration", async () => {
  expect(await mainnetIsLive(vi.fn().mockRejectedValue(Error("timeout")))) .toBe(false);
  const { config } = await import("../src/config");
  expect(config.chainId).toBe("onyx-1");
});
test("mainnet bootstrap uses network-specific RPC, wallet persistence and no Demo", async () => {
  vi.resetModules(); vi.stubGlobal("fetch", reader());
  const { initialiseNetwork } = await import("../src/networks");
  expect(await initialiseNetwork("?network=mainnet")).toBe("mainnet");
  const { config, readRpcURL } = await import("../src/config");
  expect(config.chainId).toBe("gnoland-1");
  expect(readRpcURL("status").href).toContain("rpc.gno.land");
  const { initialInstance, draftKey } = await import("../src/persistence");
  expect(initialInstance("?instance=demo")).toBe("live");
  expect(draftKey("borrow","live")).toContain("gnoland-1");
});
async function mainnetFixture() {
  vi.resetModules(); vi.stubGlobal("fetch", reader());
  const { initialiseNetwork } = await import("../src/networks");
  await initialiseNetwork("?network=mainnet");
}
test("mainnet wallet requests pin gnoland-1, refuse Demo and isolate the remembered connection", async () => {
  await mainnetFixture();
  const { config } = await import("../src/config");
  const { buildCall, rememberConnection, forgetConnection } = await import("../src/wallet");
  const { stored, walletKey } = await import("../src/persistence");
  expect(buildCall("live",config.deployer,"Repay",["1"]).networkInfo).toEqual({chainId:"gnoland-1",rpcUrl:"https://rpc.gno.land:443"});
  expect(() => buildCall("demo",config.deployer,"Repay",["1"])).toThrow("Demo is available only on Onyx");
  rememberConnection(config.deployer);
  expect(stored(walletKey)).toBeNull();
  expect(stored(walletKey+".gnoland-1")).toEqual({connected:true,address:config.deployer});
  forgetConnection(); expect(stored(walletKey+".gnoland-1")).toBeNull();
});
test("mainnet freshness uses scalar attestation reads and quorum two, without Clarion-specific calls", async () => {
  await mainnetFixture();
  const expressions: string[] = [];
  vi.stubGlobal("fetch", vi.fn(async input => {
    const url = new URL(String(input));
    if (url.pathname.endsWith("status")) return new Response(JSON.stringify({result:{sync_info:{latest_block_height:"200"}}}));
    const expression = new TextDecoder().decode(Uint8Array.from(url.searchParams.get("data")!.slice(2).match(/../g)!,byte=>parseInt(byte,16)));
    expressions.push(expression);
    const value = expression.endsWith(".MaxAgeBlocks") ? "(900 int64)" : expression.includes("g16zdeex") ? "(0 int64)\n(0 int64)\n(false bool)" : "(100000000 int64)\n(100 int64)\n(true bool)";
    return new Response(JSON.stringify({result:{response:{ResponseBase:{Data:btoa(value),Error:null}}}}));
  }));
  const { freshness } = await import("../src/chain");
  expect(await freshness("live")).toMatchObject({window:900n,required:2,fresh:2,oldest:100n});
  expect(expressions).toHaveLength(4);
  expect(expressions.join(" ")).not.toMatch(/GetParams|GetSubmissions/);
});
test("mainnet receipts reject nested chain errors and link to gnoland-1 without the Onyx indexer", async () => {
  await mainnetFixture();
  const hash="11".repeat(32);
  const response={hash,height:"123",tx_result:{ResponseBase:{Error:null}}};
  const fetcher=vi.fn().mockImplementation(async()=>new Response(JSON.stringify({result:response})));
  vi.stubGlobal("fetch",fetcher);
  const { confirmTransaction, transactionLink } = await import("../src/chain");
  expect(await confirmTransaction(hash)).toBe("123");
  expect(transactionLink(hash)).toContain("chainId=gnoland-1");
  expect(String(fetcher.mock.calls[0][0])).toContain("https://rpc.gno.land/tx");
  response.tx_result.ResponseBase.Error={message:"reverted"} as unknown as null;
  await expect(confirmTransaction(hash)).rejects.toThrow("reverted");
  response.tx_result=undefined as unknown as typeof response.tx_result;
  await expect(confirmTransaction(hash)).rejects.toThrow("receipt is unavailable");
});
test("a forced undeployed mainnet URL is blocked explicitly instead of silently opening Onyx", async () => {
  vi.resetModules(); vi.stubGlobal("fetch",reader({missing:0}));
  const { initialiseNetwork, mainnetRequestUnavailable } = await import("../src/networks");
  await initialiseNetwork("?network=mainnet");
  expect(mainnetRequestUnavailable()).toBe(true);
});
