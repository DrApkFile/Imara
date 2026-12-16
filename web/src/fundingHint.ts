import type { Network } from "./networks";

// Testnet GNOT comes from the faucet; mainnet GNOT has real value, so the
// faucet is never offered there.
export function fundingHint(network: Network): { lead: string; faucet: boolean } {
  return network === "mainnet"
    ? { lead: "You need GNOT in your wallet.", faucet: false }
    : { lead: "Get test GNOT from the faucet.", faucet: true };
}
