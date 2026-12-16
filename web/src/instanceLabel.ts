import type { Instance } from "./config";
import type { Network } from "./networks";

// Button and receipt names that make the chain obvious: Demo and Testnet both
// run on Onyx testnet; only Mainnet runs on gno.land mainnet with real GNOT.
export function instanceLabel(network: Network, instance: Instance): "Demo" | "Testnet" | "Mainnet" {
  if (network === "mainnet") return "Mainnet";
  return instance === "demo" ? "Demo" : "Testnet";
}

export const instanceHelp = {
  Demo: "Onyx testnet, fixed $1 demo price, test GNOT",
  Testnet: "Onyx testnet, real GNOT/USD price, test GNOT",
  Mainnet: "gno.land mainnet, real GNOT with real value",
} as const;
