import { afterEach, describe, expect, it, vi } from "vitest";
import { config } from "../src/config";
import {
  buildCall,
  connect,
  getAccount,
  transact,
  storageAllowance,
} from "../src/wallet";
const caller = config.deployer;
afterEach(() => vi.unstubAllGlobals());
describe("Adena calls", () => {
  it("sends native collateral only for the two receiving entry points", () => {
    for (const func of [
      "Repay",
      "CloseTrove",
      "WithdrawColl",
      "Borrow",
      "Redeem",
      "DepositSP",
      "WithdrawSP",
      "ClaimSPGains",
      "DepositSavings",
      "WithdrawSavings",
    ] as const) {
      expect(() => buildCall("live", caller, func, [], 1n)).toThrow();
      expect(buildCall("live", caller, func, []).messages[0].value.send).toBe(
        "",
      );
    }
    expect(
      buildCall("live", caller, "OpenTrove", ["2000000"], 133633646n)
        .messages[0],
    ).toEqual({
      type: "/vm.m_call",
      value: {
        caller,
        send: "133633646ugnot",
        max_deposit: "10000000ugnot",
        pkg_path: config.realms.live,
        func: "OpenTrove",
        args: ["2000000"],
      },
    });
    expect(
      buildCall("demo", caller, "AddColl", [], 1n).messages[0].value.pkg_path,
    ).toBe(config.realms.demo);
  });
  it("refuses the wrong network before signing", async () => {
    const DoContract = vi.fn();
    vi.stubGlobal("window", {
      adena: {
        GetAccount: vi.fn().mockResolvedValue({
          code: 0,
          status: "success",
          data: { address: caller, chainId: "gnoland-1" },
        }),
        DoContract,
      },
    });
    await expect(getAccount()).rejects.toThrow("Switch Adena to Onyx");
    expect(DoContract).not.toHaveBeenCalled();
  });
  it("checks wallet identity immediately before signing", async () => {
    const DoContract = vi.fn();
    vi.stubGlobal("window", {
      adena: {
        GetAccount: vi.fn().mockResolvedValue({
          code: 0,
          status: "success",
          data: {
            address: "g1ad2t233d3gqs063zq0l8ktuvz5yu3ccuz7kjdk",
            chainId: "onyx-1",
          },
        }),
        DoContract,
      },
    });
    await expect(transact("live", caller, "Repay", ["1"])).rejects.toThrow(
      "account changed",
    );
    expect(DoContract).not.toHaveBeenCalled();
  });
  it("preserves an included failed transaction hash", async () => {
    const DoContract = vi.fn().mockResolvedValue({
      code: 1,
      status: "failure",
      message: "ERR_ORACLE_UNAVAILABLE",
      data: { hash: "retained-hash" },
    });
    vi.stubGlobal("window", {
      adena: {
        GetAccount: vi.fn().mockResolvedValue({
          code: 0,
          status: "success",
          data: { address: caller, chainId: "onyx-1", coins: "100000000ugnot" },
        }),
        DoContract,
      },
    });
    await expect(transact("demo", caller, "Borrow", ["1"])).resolves.toEqual({
      hash: "retained-hash",
      error: "ERR_ORACLE_UNAVAILABLE",
    });
    expect(DoContract.mock.calls[0][0].networkInfo).toEqual({
      chainId: "onyx-1",
      rpcUrl: config.rpc,
    });
  });
  it("surfaces a rejected connection and never reads an account", async () => {
    const GetAccount = vi.fn();
    vi.stubGlobal("window", {
      adena: {
        AddEstablish: vi.fn().mockResolvedValue({
          code: 1,
          status: "failure",
          message: "User rejected",
        }),
        GetAccount,
      },
    });
    await expect(connect()).rejects.toThrow("User rejected");
    expect(GetAccount).not.toHaveBeenCalled();
  });
});
it.each(["resolved", "rejected"])(
  "reconnects to an existing Adena grant (%s response)",
  async (transport) => {
    const response = {
      code: 4001,
      status: "failure",
      type: "ALREADY_CONNECTED",
      message: "The account is already connected to this website.",
    };
    const AddEstablish =
      transport === "resolved"
        ? vi.fn().mockResolvedValue(response)
        : vi.fn().mockRejectedValue(response);
    const GetAccount = vi.fn().mockResolvedValue({
      code: 0,
      status: "success",
      data: { address: caller, chainId: "onyx-1", coins: "" },
    });
    vi.stubGlobal("window", { adena: { AddEstablish, GetAccount } });
    await expect(connect()).resolves.toMatchObject({
      address: caller,
      chainId: "onyx-1",
    });
    expect(GetAccount).toHaveBeenCalledOnce();
  },
);
it("retains a real hash in a rejected wallet response", async () => {
  vi.stubGlobal("window", {
    adena: {
      GetAccount: vi.fn().mockResolvedValue({
        code: 0,
        status: "success",
        data: { address: caller, chainId: "onyx-1", coins: "100000000ugnot" },
      }),
      DoContract: vi.fn().mockRejectedValue({
        code: 4001,
        status: "failure",
        message: "Included failure",
        data: { hash: "retained-hash" },
      }),
    },
  });
  await expect(transact("live", caller, "Repay", ["1"])).resolves.toEqual({
    hash: "retained-hash",
    error: "Included failure",
  });
});

it("bounds storage allowance using the wallet's current native balance", () => {
  expect(storageAllowance("300000000ugnot", 133633646n)).toBe(10000000n);
  expect(storageAllowance("1000000ugnot")).toBe(900000n);
  expect(storageAllowance("50000ugnot")).toBe(1n);
  expect(() => storageAllowance("100ugnot", 101n)).toThrow("Insufficient GNOT");
  expect(() => storageAllowance("unavailable")).toThrow(
    "balance is unavailable",
  );
});
