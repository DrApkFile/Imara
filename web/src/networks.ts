const owner = "g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh";
export const networks = {
  onyx: {
    chainId: "onyx-1", rpc: "https://rpc.onyx.testnets.gno.land:443",
    web: "https://onyx.testnets.gno.land", label: "Onyx testnet", rpcPrefix: "/rpc/",
    gnoswapPool: true,
    oracle: "gno.land/r/g1sp8hfpueqz79vydmjya3kzk5rx7pen2pu5nwt0/clarion/oracle/v3",
  },
  mainnet: {
    chainId: "gnoland-1", rpc: "https://rpc.gno.land:443", web: "https://gno.land",
    label: "Mainnet", rpcPrefix: "/mainnet-rpc/",
    // No IMD pool on mainnet GnoSwap yet: the app reads no pool and shows no trade link.
    gnoswapPool: false,
    oracle: "gno.land/r/" + owner + "/imara/oracle/v1",
  },
} as const;
export type Network = keyof typeof networks;
export const mainnetPaths = [
  "gno.land/p/" + owner + "/imara/mathx/v1", networks.mainnet.oracle,
  "gno.land/r/" + owner + "/imara/v2",
];
export const mainnetAttesters = [
  "g1nvjgkpzak2kuc732zehp9zs9jczc288q9lprur",
  "g1wtew5qxgqzt99qspldctzlk4y8mkmzv9dla677",
  "g16zdeexk6qhtc5vp9vuwh5sjyx6nlw8l7ckgal5",
];
let selected: Network = "onyx";
let unavailableRequest = false;
export const mainnetRequestUnavailable = () => unavailableRequest;
export const currentNetwork = () => selected;
export const networkConfig = () => networks[selected];
export async function mainnetIsLive(fetcher: typeof fetch = fetch): Promise<boolean> {
  try {
    const read = async (method: string, params = new URLSearchParams()) => {
      const response = await fetcher("/mainnet-rpc/" + method + "?" + params, {
        cache: "no-store", signal: AbortSignal.timeout(15000),
      });
      if (!response.ok) throw Error("Mainnet read unavailable");
      const raw = await response.json();
      if (raw.error || !raw.result) throw Error("Mainnet read failed");
      return raw.result;
    };
    const [status, ...packages] = await Promise.all([
      read("status"),
      ...mainnetPaths.map(path => read("abci_query", new URLSearchParams({
        path: JSON.stringify("vm/qpkgmeta_json"),
        data: "0x" + Array.from(new TextEncoder().encode(path), b => b.toString(16).padStart(2, "0")).join(""),
      }))),
    ]);
    if (status.node_info?.network !== "gnoland-1" || status.sync_info?.catching_up !== false) return false;
    return packages.every((result, index) => {
      const base = result.response?.ResponseBase ?? result.response;
      if (!base || base.Error || base.error || (base.code && base.code !== 0)) return false;
      const encoded = base.Data ?? base.data;
      if (typeof encoded !== "string") return false;
      const metadata = JSON.parse(atob(encoded));
      return metadata.status === "live" && metadata.path === mainnetPaths[index];
    });
  } catch { return false; }
}
let availability: Promise<boolean> | null = null;
export const discoverMainnet = () => availability ??= mainnetIsLive();
export async function initialiseNetwork(search: string) {
  const requested = new URLSearchParams(search).get("network");
  const available = requested === "mainnet" ? await discoverMainnet() : false;
  unavailableRequest = requested === "mainnet" && !available;
  selected = available ? "mainnet" : "onyx";
  return selected;
}
