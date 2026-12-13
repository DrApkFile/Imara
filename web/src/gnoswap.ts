import { config } from "./config";
import { query, rpc, validateNodeStatus } from "./chain";

export const wrappedGnot = "gno.land/r/gnoland/wugnot.wugnot";
export const swapFee = 3000;
export const imdPool = () => config.realms.live + ".IMD:" + wrappedGnot + ":" + swapFee;
export function tradeLink() {
  const url = new URL(config.network === "onyx" ? "https://onyx.gnoswap.io/swap" : "https://gnoswap.io/swap");
  url.searchParams.set("from", config.realms.live + ".IMD");
  url.searchParams.set("to", wrappedGnot);
  return url.href;
}
export type PoolQuote = { sqrtPriceX96: string; liquidity: string; height: string; at: number };
export function unsignedString(text: string) {
  const match = /^\("([0-9]{1,80})" string\)\s*\(undefined\)\s*$/.exec(text);
  if (!match) throw Error("GnoSwap returned an invalid value or a pool error");
  return BigInt(match[1]);
}
export function validQuote(value: unknown): value is PoolQuote {
  if (!value || typeof value !== "object") return false;
  const q = value as PoolQuote;
  return typeof q.sqrtPriceX96 === "string" && /^\d{1,49}$/.test(q.sqrtPriceX96) &&
    BigInt(q.sqrtPriceX96) >= 4295128739n && BigInt(q.sqrtPriceX96) < 1461446703485210103287273052203988822378723970342n &&
    typeof q.liquidity === "string" && /^\d{1,39}$/.test(q.liquidity) && BigInt(q.liquidity) > 0n && BigInt(q.liquidity) < (1n << 128n) &&
    typeof q.height === "string" && /^\d{1,20}$/.test(q.height) && BigInt(q.height) > 0n &&
    typeof q.at === "number" && q.at <= Date.now() + 30000 && Date.now() - q.at < 7 * 86400000;
}
// wugnot's registry decimals are 0 because its unit is ugnot. Both this IMD
// and native GNOT have 1e6 base units per displayed token; no 1e6 adjustment.
export function gnotPerImd8(sqrtPriceX96: bigint) {
  return sqrtPriceX96 * sqrtPriceX96 * 100000000n / (1n << 192n);
}
export const imdUsd8 = (sqrtPriceX96: bigint, gnotUsd8: bigint) =>
  sqrtPriceX96 * sqrtPriceX96 * gnotUsd8 / (1n << 192n);
export async function readPoolQuote(signal?: AbortSignal): Promise<PoolQuote> {
  const pool = JSON.stringify(imdPool());
  const [sqrt, liquidity, node] = await Promise.all([
    query("vm/qeval", "gno.land/r/gnoswap/pool.GetSlot0SqrtPriceX96(" + pool + ")", signal),
    query("vm/qeval", "gno.land/r/gnoswap/pool.GetLiquidity(" + pool + ")", signal),
    rpc("status", {}, signal),
  ]);
  validateNodeStatus(node);
  const value = { sqrtPriceX96: unsignedString(sqrt).toString(), liquidity: unsignedString(liquidity).toString(),
    height: String(node.sync_info.latest_block_height), at: Date.now() };
  if (!validQuote(value)) throw Error("GnoSwap pool is missing, empty or returned invalid data");
  return value;
}
