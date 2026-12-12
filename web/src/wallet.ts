import { config, type Instance } from "./config";
import { errorText, validAddress } from "./chain";
import { store, stored, walletKey } from "./persistence";
export type WalletAccount = { address: string; chainId: string; coins: string };
export type WalletResponse<T> = {
  code: number;
  status: string;
  type?: string;
  message: string;
  data: T;
};
export type Call = {
  type: "/vm.m_call";
  value: {
    caller: string;
    send: string;
    max_deposit: string;
    pkg_path: string;
    func: string;
    args: string[];
  };
};
export type WalletRequest = {
  messages: Call[];
  memo: string;
  networkInfo: { chainId: string; rpcUrl: string };
};
export type Adena = {
  AddEstablish(
    name: string,
    chainIds?: string | string[],
  ): Promise<WalletResponse<unknown>>;
  GetAccount(): Promise<WalletResponse<WalletAccount>>;
  DoContract(
    request: WalletRequest,
  ): Promise<WalletResponse<{ hash?: string; height?: string }>>;
};
declare global {
  interface Window {
    adena?: Adena;
  }
}
export const walletUnavailableMessage =
  "Adena isn't available in this tab. If it is installed and enabled, its browser extension may have failed to start. Reload the tab or check Adena's extension errors.";
export function wallet() {
  if (!window.adena) throw Error(walletUnavailableMessage);
  return window.adena;
}
function connectionProvider() {
  const provider = window.adena;
  return provider &&
    typeof provider.AddEstablish === "function" &&
    typeof provider.GetAccount === "function"
    ? provider
    : null;
}
function accepted<T>(response: WalletResponse<T>) {
  if (response.code !== 0 || response.status !== "success")
    throw Error(response.message || "Adena refused the request");
  return response.data;
}
export async function getAccount() {
  const a = accepted(await wallet().GetAccount());
  if (!validAddress(a.address))
    throw Error("Adena returned an invalid address");
  if (a.chainId !== config.chainId)
    throw Error("Switch Adena to " + config.label + " (" + config.chainId + "), then connect again.");
  return a;
}
export async function waitForAdena(): Promise<Adena> {
  const ready = connectionProvider();
  if (ready) return ready;
  return new Promise((resolve, reject) => {
    const check = () => {
      const provider = connectionProvider();
      if (provider) {
        cleanup();
        resolve(provider);
      }
    };
    const interval = setInterval(check, 100);
    const timeout = setTimeout(() => {
      cleanup();
      const provider = connectionProvider();
      if (provider) resolve(provider);
      else reject(Error(walletUnavailableMessage));
    }, 3000);
    const cleanup = () => {
      clearInterval(interval);
      clearTimeout(timeout);
      window.removeEventListener("load", check);
    };
    // Adena documents window.adena, without a dedicated ready event.
    // Also check at window load for extensions injected during page startup.
    window.addEventListener("load", check);
    check();
  });
}
export async function connect() {
  await waitForAdena();
  const alreadyConnected = (value: unknown) =>
    typeof value === "object" &&
    value !== null &&
    "type" in value &&
    value.type === "ALREADY_CONNECTED";
  try {
    const response = await wallet().AddEstablish("Imara", [config.chainId]);
    if (!alreadyConnected(response)) accepted(response);
  } catch (error) {
    if (!alreadyConnected(error)) throw error;
  }
  const account = await getAccount();
  rememberConnection(account.address);
  return account;
}
export function rememberConnection(address: string) {
  store(walletKey + (config.network === "mainnet" ? ".gnoland-1" : ""), { connected: true, address });
}
export function forgetConnection() {
  store(walletKey + (config.network === "mainnet" ? ".gnoland-1" : ""), null);
}
export async function restoreConnection(
  isCurrent = () => true,
): Promise<WalletAccount | null> {
  const saved = stored(walletKey + (config.network === "mainnet" ? ".gnoland-1" : ""));
  if (
    !saved ||
    typeof saved !== "object" ||
    !("connected" in saved) ||
    saved.connected !== true ||
    !("address" in saved) ||
    typeof saved.address !== "string" ||
    !validAddress(saved.address)
  ) {
    forgetConnection();
    return null;
  }
  try {
    await waitForAdena();
    if (!isCurrent()) return null;
    const current = await getAccount();
    if (isCurrent() && current.address === saved.address) return current;
  } catch {
    /* A silent restore must never open a connection prompt or show an error. */
  }
  if (isCurrent()) forgetConnection();
  return null;
}
export const functions = [
  "OpenTrove",
  "AddColl",
  "WithdrawColl",
  "Borrow",
  "Repay",
  "CloseTrove",
  "ClaimSurplus",
  "Liquidate",
  "DepositSP",
  "WithdrawSP",
  "ClaimSPGains",
  "DepositSavings",
  "WithdrawSavings",
  "Redeem",
] as const;
export type Action = (typeof functions)[number];
export function storageAllowance(coins: string, send = 0n) {
  if (
    typeof coins !== "string" ||
    (coins !== "" &&
      !/^\d+[a-z][a-z0-9/._-]*(?:,\d+[a-z][a-z0-9/._-]*)*$/.test(coins))
  )
    throw Error("Adena native balance is unavailable");
  const native = coins.match(/(?:^|,)(\d+)ugnot(?:,|$)/);
  const balance = native ? BigInt(native[1]) : 0n;
  if (send > balance) throw Error("Insufficient GNOT for collateral");
  const left = balance - send;
  const allowance =
    left > config.storageGasBufferUgnot
      ? left - config.storageGasBufferUgnot
      : 1n;
  return allowance < config.maxStorageDepositUgnot
    ? allowance
    : config.maxStorageDepositUgnot;
}
export function buildCall(
  instance: Instance,
  caller: string,
  func: Action,
  args: string[],
  send = 0n,
  maxDeposit: bigint = config.maxStorageDepositUgnot,
): WalletRequest {
  if (config.network === "mainnet" && instance === "demo")
    throw Error("Demo is available only on Onyx testnet");
  if (!validAddress(caller) || !functions.includes(func))
    throw Error("Invalid contract call");
  if (send < 0n || (send > 0n && func !== "OpenTrove" && func !== "AddColl"))
    throw Error("Native GNOT is allowed only for OpenTrove and AddColl");
  if ((func === "OpenTrove" || func === "AddColl") && send <= 0n)
    throw Error("Collateral must be positive");
  return {
    messages: [
      {
        type: "/vm.m_call",
        value: {
          caller,
          send: send ? send.toString() + "ugnot" : "",
          max_deposit: maxDeposit.toString() + "ugnot",
          pkg_path: config.realms[instance],
          func,
          args,
        },
      },
    ],
    memo: "Imara · " + (instance === "demo" ? "DEMO · " : "") + func,
    networkInfo: { chainId: config.chainId, rpcUrl: config.rpc },
  };
}
export async function transact(
  instance: Instance,
  caller: string,
  func: Action,
  args: string[],
  send = 0n,
) {
  const current = await getAccount();
  if (current.address !== caller)
    throw Error("Adena account changed. Reconnect before submitting.");
  let response: WalletResponse<{ hash?: string; height?: string }>;
  try {
    response = await wallet().DoContract(
      buildCall(
        instance,
        caller,
        func,
        args,
        send,
        storageAllowance(current.coins, send),
      ),
    );
  } catch (error) {
    if (
      typeof error === "object" &&
      error !== null &&
      "data" in error &&
      typeof error.data === "object" &&
      error.data !== null &&
      "hash" in error.data &&
      typeof error.data.hash === "string"
    )
      return { hash: error.data.hash, error: errorText(error) };
    throw error;
  }
  // A reverted transaction may still have a real hash: preserve it for display.
  return {
    hash: response.data?.hash ?? null,
    error:
      response.code === 0 && response.status === "success"
        ? null
        : response.message || "Transaction failed",
  };
}
