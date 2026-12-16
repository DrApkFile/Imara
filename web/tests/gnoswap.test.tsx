import { afterEach, expect, it, vi } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { config } from "../src/config";
import { gnotPerImd8, imdPool, imdUsd8, readPoolQuote, tradeLink, unsignedString, validQuote } from "../src/gnoswap";
import { MarketStrip } from "../src/MarketStrip";
import { store } from "../src/persistence";
const sqrt = 403562992171650690108994391053n;
const quote = () => ({ sqrtPriceX96: sqrt.toString(), liquidity: "5093681", height: "1819713", at: Date.now() });
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); store("imara.gnoswap.v1.onyx-1." + imdPool(), null); });
it("converts the real Q96 pool ratio using ugnot units without a false 1e6 decimals multiplier", () => {
  expect(gnotPerImd8(sqrt)).toBe(2594558691n);
  expect(imdUsd8(sqrt, 3854220n)).toBe(99999999n);
});
it("rejects missing pools and returned getter errors instead of inventing a price", () => {
  expect(unsignedString('("1" string)\n(undefined)')).toBe(1n);
  for (const text of ['("1" string)\n("error" string)', '(0 uint64)', '("" string)\n(undefined)']) expect(() => unsignedString(text)).toThrow();
  expect(validQuote({ ...quote(), liquidity: "0" })).toBe(false);
  expect(validQuote({ ...quote(), at: Date.now() - 8 * 86400000 })).toBe(false);
  expect(validQuote({ ...quote(), sqrtPriceX96: "0" })).toBe(false);
});
it("links the precise Live IMD token and wrapped GNOT using GnoSwap's real from/to fields", () => {
  const url = new URL(tradeLink());
  expect(url.origin).toBe("https://onyx.gnoswap.io");
  expect(url.searchParams.get("from")).toBe(config.realms.live + ".IMD");
  expect(url.searchParams.get("from")).not.toContain("demo");
  expect(url.searchParams.get("to")).toBe("gno.land/r/gnoland/wugnot.wugnot");
});
it("does not show Live token trading as Demo IMD trading", () => {
  expect(renderToStaticMarkup(<MarketStrip instance="demo" revision={0} oracle={{data:null,error:null}} />)).toBe("");
});
it("shows the target peg separately and labels a cached pool ratio historical without USD promotion", () => {
  store("imara.gnoswap.v1.onyx-1." + imdPool(), quote());
  const html = renderToStaticMarkup(<MarketStrip instance="live" revision={0} oracle={{ data: { price: 3854220n, available: true, height: "1", source: "fixture" }, error: null }} />);
  expect(html).toContain("Target peg"); expect(html).toContain("$1"); expect(html).toContain("25.94558691 GNOT");
  expect(html).toContain("refreshing"); expect(html).toContain("Last pool read"); expect(html).toContain("USD conversion needs fresh");
  expect(html).not.toContain("$0.999999");
});
it("reads only the selected immutable Live pool and checks nonzero liquidity and chain identity", async () => {
  const expressions:string[]=[];
  vi.stubGlobal("fetch", vi.fn(async (input:URL) => {
    if(input.pathname.endsWith("status")) return new Response(JSON.stringify({result:{node_info:{network:"onyx-1"},sync_info:{catching_up:false,latest_block_height:"123"}}}));
    const expr=Buffer.from(input.searchParams.get("data")!.slice(2),"hex").toString(); expressions.push(expr);
    const text=expr.includes("GetLiquidity")?'("5093681" string)\n(undefined)':`("${sqrt}" string)\n(undefined)`;
    return new Response(JSON.stringify({result:{response:{ResponseBase:{Data:btoa(text),Error:null}}}}));
  }));
  expect(await readPoolQuote()).toMatchObject({sqrtPriceX96:sqrt.toString(),liquidity:"5093681",height:"123"});
  expect(expressions).toHaveLength(2); expect(expressions.every(expr=>expr.includes(imdPool()))).toBe(true);
});
it("rejects a wrong-chain pool result", async () => {
  vi.stubGlobal("fetch", vi.fn(async (input:URL) => new Response(JSON.stringify({result:input.pathname.endsWith("status")?{node_info:{network:"gnoland-1"},sync_info:{catching_up:false}}:{response:{ResponseBase:{Data:btoa(`("${sqrt}" string)\n(undefined)`),Error:null}}}}))));
  await expect(readPoolQuote()).rejects.toThrow("expected onyx-1");
});

it("links mainnet to the mainnet GnoSwap host without leaking Onyx", () => {
  vi.spyOn(config, "network", "get").mockReturnValue("mainnet");
  expect(new URL(tradeLink()).origin).toBe("https://gnoswap.io");
});

it("shows mainnet as having no pool yet, with no pool read, error or trade link", () => {
  vi.spyOn(config, "gnoswapPool", "get").mockReturnValue(false);
  vi.spyOn(config, "label", "get").mockReturnValue("Mainnet");
  const fetcher = vi.fn(); vi.stubGlobal("fetch", fetcher);
  const html = renderToStaticMarkup(<MarketStrip instance="live" revision={0} oracle={{ data: { price: 4034216n, available: true, height: "1", source: "fixture" }, error: null }} />);
  expect(html).toContain("No pool yet"); expect(html).toContain("no IMD pool on Mainnet GnoSwap yet");
  expect(html).not.toContain("Trade on GnoSwap"); expect(html).not.toContain("Pool quote unavailable"); expect(html).not.toContain("invalid value");
  expect(fetcher).not.toHaveBeenCalled();
});
