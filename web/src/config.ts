export const config = {
  chainId: "onyx-1",
  rpc: "https://rpc.onyx.testnets.gno.land:443",
  web: "https://onyx.testnets.gno.land",
  scan: "https://gnoscan.io/transactions/details",
  faucet: "https://faucet.gno.land",
  deployer: "g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh",
  maxStorageDepositUgnot: 10_000_000n,
  storageGasBufferUgnot: 100_000n,
  realms: {
    live: "gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2",
    demo: "gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/demo3",
  },
  clarion:
    "gno.land/r/g1sp8hfpueqz79vydmjya3kzk5rx7pen2pu5nwt0/clarion/oracle/v3",
} as const;
export type Instance = keyof typeof config.realms;
export function readRpcURL(method: string) {
  if (!["status", "abci_query", "tx"].includes(method))
    throw Error("Unsupported RPC read");
  return typeof location !== "undefined" && /^https?:$/.test(location.protocol)
    ? new URL("/rpc/" + method, location.origin)
    : new URL(config.rpc + "/" + method);
}
export const realmLink = (instance: Instance) =>
  config.web + "/" + config.realms[instance].replace("gno.land/", "");
export function positionURL(instance: Instance, address: string) {
  if (typeof location !== "undefined" && /^https?:$/.test(location.protocol)) {
    const url = new URL("/api/position", location.origin);
    url.searchParams.set("instance", instance); url.searchParams.set("address", address);
    return url.href;
  }
  return realmLink(instance) + ":trove/" + address;
}
