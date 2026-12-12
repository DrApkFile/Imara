import { config, type Instance } from "./config";
import { fmt } from "./math";
import { stored, store } from "./persistence";
import type { Action } from "./wallet";

export type Activity = {
  id: string; address: string; instance: Instance; action: Action; amount: string;
  hash: string | null; height: string | null;
  state: "review" | "submitted" | "confirmed" | "failed" | "unconfirmed";
  message: string; at: string; updatedAt: string;
};
const states = new Set(["review", "submitted", "confirmed", "failed", "unconfirmed"]);
const key = (address: string) => "imara.activity.v1." + config.chainId + "." + address;
export function recentActivity(address: string | null): Activity[] {
  if (!address) return [];
  const value = stored(key(address));
  if (!Array.isArray(value)) return [];
  return value.filter((entry): entry is Activity =>
    !!entry && typeof entry === "object" && entry.address === address &&
    typeof entry.id === "string" && typeof entry.action === "string" &&
    typeof entry.amount === "string" && typeof entry.message === "string" &&
    typeof entry.at === "string" && typeof entry.updatedAt === "string" &&
    (entry.instance === "live" || entry.instance === "demo") && states.has(entry.state) &&
    (entry.hash === null || (typeof entry.hash === "string" && entry.hash.length <= 256)) &&
    (entry.height === null || typeof entry.height === "string")
  ).slice(0, 30);
}
export function rememberActivity(entry: Activity) {
  const entries = recentActivity(entry.address).filter((previous) => previous.id !== entry.id);
  store(key(entry.address), [entry, ...entries].slice(0, 30));
}
export const actionNames: Record<Action, string> = {
  OpenTrove: "Open trove", AddColl: "Add collateral", WithdrawColl: "Withdraw collateral",
  Borrow: "Borrow IMD", Repay: "Repay IMD", CloseTrove: "Close trove",
  ClaimSurplus: "Claim surplus", Liquidate: "Liquidate trove",
  DepositSP: "Deposit to Stability Pool", WithdrawSP: "Withdraw from Stability Pool",
  ClaimSPGains: "Claim Stability Pool gains", DepositSavings: "Deposit to Savings",
  WithdrawSavings: "Withdraw Savings shares", Redeem: "Redeem IMD",
};
export function actionAmount(action: Action, args: string[], send: bigint,
  position?: { collateral: bigint | null; neededToClose: bigint | null; spGain: bigint | null; surplus: bigint | null }) {
  const input = args[0] && /^\d+$/.test(args[0]) ? BigInt(args[0]) : null;
  const amount = (value: bigint | null | undefined, unit: string) => fmt(value, 6, 6) + " " + unit;
  if (action === "OpenTrove") return amount(send, "GNOT locked") + " · " + amount(input, "IMD borrowed");
  if (action === "AddColl") return amount(send, "GNOT");
  if (action === "WithdrawColl") return amount(input, "GNOT");
  if (action === "WithdrawSavings") return amount(input, "sIMD");
  if (action === "CloseTrove") return amount(position?.neededToClose, "IMD repaid") + " · " + amount(position?.collateral, "GNOT released");
  if (action === "ClaimSPGains") return amount(position?.spGain, "GNOT");
  if (action === "ClaimSurplus") return amount(position?.surplus, "GNOT");
  if (action === "Liquidate") return "Trove " + args[0];
  return amount(input, "IMD");
}
