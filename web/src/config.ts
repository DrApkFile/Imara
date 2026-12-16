import { currentNetwork, networkConfig } from "./networks";
export const config = {
  get chainId() { return networkConfig().chainId; },
  get network() { return currentNetwork(); },
  get label() { return networkConfig().label; },
  get gnoswapPool(): boolean { return networkConfig().gnoswapPool; },
  get rpc() { return networkConfig().rpc; },
  get web() { return networkConfig().web; },
  scan: "https://gnoscan.io/transactions/details",
  faucet: "https://faucet.gno.land",
  deployer: "g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh",
  maxStorageDepositUgnot: 10_000_000n,
  storageGasBufferUgnot: 100_000n,
  realms: {
    live: "gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2",
    demo: "gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/demo3",
  },
  get clarion() { return networkConfig().oracle; },
} as const;
export type Instance = keyof typeof config.realms;
export function readRpcURL(method: string) {
  if (!["status", "abci_query", "tx"].includes(method))
    throw Error("Unsupported RPC read");
  return typeof location !== "undefined" && /^https?:$/.test(location.protocol)
    ? new URL(networkConfig().rpcPrefix + method, location.origin)
    : new URL(config.rpc + "/" + method);
}
export function readRpcURLs(method: string): URL[] {
  const primary = readRpcURL(method);
  return config.network === "onyx" && typeof location !== "undefined" && /^https?:$/.test(location.protocol)
    ? [primary, new URL("/rpc-backup/" + method, location.origin)]
    : [primary];
}
export const realmLink = (instance: Instance) =>
  config.web + "/" + config.realms[instance].replace("gno.land/", "");
export function positionURL(instance: Instance, address: string) {
  if (typeof location !== "undefined" && /^https?:$/.test(location.protocol)) {
    const url = new URL("/api/position", location.origin);
    url.searchParams.set("instance", instance);
    if (config.network === "mainnet") url.searchParams.set("network", "mainnet"); url.searchParams.set("address", address);
    return url.href;
  }
  return realmLink(instance) + ":trove/" + address;
}
