import { config, type Instance } from "./config";
import { query, rpc, validateNodeStatus } from "./chain";
import { stored, store } from "./persistence";
import { emptyUsage, scanUsage, validateUsage, type UsageReader, type UsageSnapshot } from "./usageCore";

export const usageKey = (instance: Instance) => "imara.usage.v1." + config.chainId + "." + config.realms[instance];
export function cachedUsage(instance: Instance): UsageSnapshot | null {
  try { return validateUsage(stored(usageKey(instance)), config.chainId, config.realms[instance]); }
  catch { return null; }
}
export const usageRead: UsageReader = async <T>(query: string, signal?: AbortSignal): Promise<T> => {
  const endpoint = config.network === "mainnet" ? "/mainnet-indexer" : "/indexer";
  for (let attempt = 0; ; attempt++) {
    try {
      const response = await fetch(endpoint, { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query }), cache: "no-store",
        signal: signal ? AbortSignal.any([signal, AbortSignal.timeout(15000)]) : AbortSignal.timeout(15000) });
      if (!response.ok) throw Error("Usage indexer HTTP " + response.status);
      const raw = await response.json();
      if (raw.errors || !raw.data) throw Error("Usage indexer could not verify this read");
      return raw.data;
    } catch (error) {
      if (signal?.aborted || attempt === 2) throw error;
      await new Promise<void>((resolve, reject) => {
        const done = () => { signal?.removeEventListener("abort", cancel); resolve(); };
        const timer = setTimeout(done, 500 * 2 ** attempt);
        const cancel = () => { clearTimeout(timer); reject(signal?.reason ?? Error("Cancelled")); };
        signal?.addEventListener("abort", cancel, { once: true });
      });
    }
  }
};
export async function refreshUsage(instance: Instance, signal: AbortSignal,
  showSeed: (value: UsageSnapshot) => void, progress?: (pages: number, height: number) => void) {
  const chainId = config.chainId, realm = config.realms[instance];
  let seed = cachedUsage(instance);
  if (config.network === "onyx") {
    try {
      const response = await fetch("/usage/onyx-" + instance + ".json", { cache: "no-cache", signal });
      if (!response.ok) throw Error("Usage baseline unavailable");
      const baseline = validateUsage(await response.json(), chainId, realm);
      if (!seed || baseline.throughHeight > seed.throughHeight) seed = baseline;
    } catch (error) { if (signal.aborted || !seed) throw error; }
  } else if (!seed) {
    const meta = JSON.parse(await query("vm/qpkgmeta_json", realm, signal));
    if (meta.path !== realm || meta.status !== "live") throw Error("Mainnet realm is not active yet");
    seed = emptyUsage(chainId, realm, meta.height);
  }
  if (!seed) throw Error("Usage baseline unavailable");
  if (seed.updatedAt) { showSeed(seed); store(usageKey(instance), seed); }
  const node = await rpc("status", {}, signal);
  validateNodeStatus(node);
  const height = String(node.sync_info?.latest_block_height ?? "");
  if (!/^[1-9]\d*$/.test(height)) throw Error("Usage chain height unavailable");
  if (seed.throughHeight > Number(height)) throw Error("Usage coverage is ahead of the selected chain");
  const result = await scanUsage(seed, usageRead, signal, progress);
  signal.throwIfAborted();
  store(usageKey(instance), result);
  return result;
}
