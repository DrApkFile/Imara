import { chromium, firefox, webkit, expect } from "@playwright/test";
import fs from "node:fs";
const base = process.env.IMARA_WEB_URL ?? "http://127.0.0.1:5178";
const engine = process.env.IMARA_BROWSER ?? "chromium";
const output =
  process.env.IMARA_CHECK_OUTPUT ??
  "../evidence/web/fresh-account/browser-" + engine + ".json";
const browser = await { chromium, firefox, webkit }[engine].launch(
  engine === "chromium" ? { executablePath: "/usr/bin/chromium" } :
    process.env.IMARA_BROWSER_EXECUTABLE ? { executablePath: process.env.IMARA_BROWSER_EXECUTABLE } : {},
);
const address = "g18m7y7a9kdq08k07pcv9jfa7p8s24jk4ha54yrf";
const other = "g1ad2t233d3gqs063zq0l8ktuvz5yu3ccuz7kjdk";
const context = await browser.newContext();
const page = await context.newPage();
const checks = [],
  errors = [];
let user = address,
  grants = 0,
  accounts = 0,
  signs = 0,
  pendingTx = false,
  advanced = false,
  revert = false;
let failures = new Set();
let slowPage = null,
  slowSavings = null,
  slowNativeReads = 0;
let accountReadsAfterTx = 0;
let polls = 0;
const hash = "A".repeat(64);
page.on("pageerror", (e) => errors.push(String(e)));
await page.exposeFunction("qaAccount", () => {
  accounts++;
  return { address: user, chainId: "onyx-1", coins: "100000000ugnot" };
});
await page.exposeFunction("qaGrant", () => {
  grants++;
});
await page.exposeFunction("qaSign", () => {
  signs++;
  if (!revert) pendingTx = true;
  return {
    code: revert ? 1 : 0,
    status: revert ? "failure" : "success",
    message: revert ? "fixture transaction refused" : "",
    data: { hash },
  };
});
await page.addInitScript(() => {
  setTimeout(() => {
    window.adena = {
      AddEstablish: async () => {
        await window.qaGrant();
        return { code: 0, status: "success", data: {} };
      },
      GetAccount: async () => ({
        code: 0,
        status: "success",
        data: await window.qaAccount(),
      }),
      DoContract: async () => window.qaSign(),
    };
  }, 800);
});
const params =
  "MCR bps: 15000 borrow fee bps: 50 redemption fee bps: 50 reserve micro-IMD: 500000 minimum net debt (micro-IMD): 2000000 UnallocatedRedemptionFees (ugnot): 0";
const home =
  "Total collateral (ugnot): 0 debt (micro-IMD): 0 troves: 0 Native custody (ugnot): 0 assigned: 0 protocol dust and unsolicited transfers: 0 SP deposits (micro-IMD): 0";
const savings =
  "Vault assets (micro-IMD): 0 shares: 0 virtual assets and shares: 1000000 Share price (micro-IMD per 1e6 shares, including virtual offset): 1000000 Total fees to savers (micro-IMD): 0 Realised annualised rate since launch: not enough history. Estimate:";
// Keep the isolated interaction suite independent of external font hosts.
await context.route(/^https:\/\/fonts\.(googleapis|gstatic)\.com\//, (route) =>
  route.abort(),
);
await context.route("**/rpc/**", async (route) => {
  const url = new URL(route.request().url());
  if (url.pathname === "/rpc/status") {
    if (pendingTx) polls++;
    return route.fulfill({
      json: {
        result: {
          node_info: { network: "onyx-1" },
          sync_info: {
            catching_up: false,
            latest_block_height: pendingTx ? (advanced ? "301" : "300") : "300",
          },
        },
      },
    });
  }
  if (url.pathname === "/rpc/tx")
    return route.fulfill({
      json: {
        result: { height: "300", tx_result: { ResponseBase: { Error: null } } },
      },
    });
  const expr = Buffer.from(
    (url.searchParams.get("data") ?? "").replace(/^0x/, ""),
    "hex",
  ).toString();
  if (pendingTx && expr.includes("address(")) accountReadsAfterTx++;
  if (route.request().frame().page() === slowPage) {
    if ((url.searchParams.get("path") ?? "").includes("bank/balances"))
      slowNativeReads++;
    if (expr.includes("SavingsSharesOf") && slowSavings) await slowSavings;
  }
  const failed = [...failures].some((fn) => expr.includes(fn));
  if (failed)
    return route.fulfill({
      json: {
        result: {
          response: {
            ResponseBase: {
              Error: { message: "fixture read failed" },
              Log: "fixture read failed",
            },
          },
        },
      },
    });
  let text = "(0 uint64)";
  if (expr.endsWith(":params")) text = params;
  else if (expr.endsWith(":troves")) text = "Troves (ascending NICR)";
  else if (expr.endsWith(":savings")) text = savings;
  else if (expr.endsWith(":")) text = home;
  else if (expr.includes("OraclePrice()"))
    text =
      '(100000000 uint64)\n(true bool)\n("Demo fixture set at height 299" string)';
  else if (expr.includes("GetParams()")) text = "(900 int64),(3 int)";
  else if (expr.includes("DemoPriceMaxAgeBlocks")) text = "(900 int64)";
  else if (expr.includes("GetSubmissions")) text = "";
  else if (expr.includes("GetTrove"))
    text =
      pendingTx && advanced
        ? "(6000000 uint64),(3515000 uint64)"
        : "(0 uint64),(0 uint64)";
  else if (expr.includes("BalanceOf"))
    text = pendingTx && advanced ? "(3000000 uint64)" : "(0 uint64)";
  else if ((url.searchParams.get("path") ?? "").includes("bank/balances"))
    text = pendingTx && advanced ? '"94000000ugnot"' : '"100000000ugnot"';
  return route.fulfill({
    json: {
      result: {
        response: {
          ResponseBase: { Data: Buffer.from(text).toString("base64") },
        },
      },
    },
  });
});
await context.route("**/api/position?**", async (route) => {
  const owner = new URL(route.request().url()).searchParams.get("address");
  const hasTrove = pendingTx && advanced;
  return route.fulfill({ contentType: "text/plain", body: `# Imara\nOwner: ${owner}\nCollateral (ugnot): ${hasTrove ? 6000000 : 0}; debt (micro-IMD): ${hasTrove ? 3515000 : 0}\nIMD needed to close (micro-IMD): ${hasTrove ? 3015000 : 0}; owner's IMD balance (micro-IMD): ${hasTrove ? 3000000 : 0}\nSurplus (ugnot): 0` });
});
await context.route("**/indexer", async (route) => {
  const query = route.request().postDataJSON().query;
  if (query.includes("getTransactions")) return route.fulfill({ json: { data: {
    getTransactions: [{ hash, block_height: 300, success: true, response: { error: null, log: "" } }],
  } } });
  if (pendingTx) polls++;
  return route.fulfill({ json: { data: { latestBlockHeight: advanced ? 301 : 300 } } });
});
const refresh = () =>
  page.getByRole("button", { name: "Refresh", exact: true });
const open = () =>
  page.getByRole("button", { name: "Open trove", exact: true });
const row = (label) =>
  page
    .locator(".detail-row")
    .filter({ has: page.locator("span", { hasText: label }) });
try {
  await page.goto(base + "/borrow?instance=demo", {
    waitUntil: "domcontentloaded",
  });
  await expect(page.locator(".wallet-button")).toHaveText("Connect Adena");
  expect(accounts).toBe(0);
  expect(grants).toBe(0);
  await expect(refresh()).toBeEnabled();
  await page.locator(".wallet-button").click();
  await expect(page.locator(".wallet-button")).toContainText("g18m7y7");
  await expect(row("Available GNOT")).toContainText("100 GNOT");
  await expect(row("Locked collateral")).toContainText("0 GNOT");
  await expect(row("Your IMD balance")).toContainText("0 IMD");
  await page.locator("#open-collateral").fill("5");
  await page.locator("#open-borrow").fill("3");
  await expect(open()).toBeDisabled();
  await expect(page.locator(".form-hint")).toContainText("150%");
  checks.push(
    "Fresh funded no-trove address displays zeros; 5 GNOT / 3 IMD correctly fails 150% including fees and reserve",
  );
  await page.locator("#open-collateral").fill("6");
  await expect(open()).toBeEnabled();
  checks.push("6 GNOT / 3 IMD enables Open with valid essential data");
  failures = new Set(["SavingsSharesOf", "TotalSupply"]);
  await expect(refresh()).toBeEnabled();
  await refresh().click();
  await expect(page.locator(".read-details").filter({ hasText: "SavingsSharesOf" })).toContainText("SavingsSharesOf");
  await expect(open()).toBeEnabled();
  await expect(page.locator(".workspace-meta")).toContainText(
    "price available",
  );
  checks.push(
    "Optional savings and aggregate supply failure preserves price, native balance and enabled Open; exact read details shown",
  );
  const beforeReloadGrants = grants,
    beforeReloadAccounts = accounts;
  await expect(refresh()).toBeEnabled();
  await page.reload({ waitUntil: "domcontentloaded" });
  await expect(page.locator(".wallet-button")).toContainText("g18m7y7");
  await expect(page.locator("#open-collateral")).toHaveValue("6");
  await expect(page.locator("#open-borrow")).toHaveValue("3");
  await expect(
    page.getByRole("button", { name: "Demo", exact: true }),
  ).toHaveAttribute("aria-pressed", "true");
  expect(page.url()).toContain("?instance=demo");
  expect(grants).toBe(beforeReloadGrants);
  expect(accounts).toBeGreaterThan(beforeReloadAccounts);
  checks.push(
    "Reload restores demo URL, form and wallet after delayed injection, using GetAccount without another AddEstablish",
  );
  await page.goto(base + "/borrow?instance=live", {
    waitUntil: "domcontentloaded",
  });
  await expect(
    page.getByRole("button", { name: "Testnet", exact: true }),
  ).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator("#open-collateral")).toHaveValue("");
  await expect(refresh()).toBeEnabled();
  await page.getByRole("button", { name: "Demo", exact: true }).click();
  await expect(page.locator("#open-collateral")).toHaveValue("6");
  checks.push(
    "URL instance overrides stored preference; drafts are separate by instance",
  );
  await expect(refresh()).toBeEnabled();
  await page.getByRole("link", { name: "Earn", exact: true }).click();
  await page.locator("#sp-amount").fill("1");
  await page.locator("#savings-amount").fill("2");
  await expect(refresh()).toBeEnabled();
  await page.reload({ waitUntil: "domcontentloaded" });
  await expect(page.locator("#sp-amount")).toHaveValue("1");
  await expect(page.locator("#savings-amount")).toHaveValue("2");
  expect(new URL(page.url()).pathname).toBe("/earn");
  await expect(refresh()).toBeEnabled();
  await page.getByRole("link", { name: "Redeem", exact: true }).click();
  await page.locator("#redeem-amount").fill("0.5");
  await expect(refresh()).toBeEnabled();
  await page.reload({ waitUntil: "domcontentloaded" });
  await expect(page.locator("#redeem-amount")).toHaveValue("0.5");
  checks.push("Earn and Redeem drafts and page paths survive reloads");
  user = other;
  await expect(refresh()).toBeEnabled();
  await page.reload({ waitUntil: "domcontentloaded" });
  await expect(page.locator(".wallet-button")).toHaveText("Connect Adena");
  await expect
    .poll(() => page.evaluate(() => localStorage.getItem("imara.wallet.v1")))
    .toBeNull();
  await expect(page.getByRole("alert")).toHaveCount(0);
  expect(grants).toBe(beforeReloadGrants);
  checks.push(
    "Changed address on reload clears remembered connection silently",
  );
  await expect(refresh()).toBeEnabled();
  await page.locator(".wallet-button").click();
  await expect(page.locator(".wallet-button")).toContainText("g1ad2t");
  await expect(refresh()).toBeEnabled();
  await page.locator(".wallet-button").click();
  await page.getByRole("button", { name: "Disconnect", exact: true }).click();
  const beforeDisconnectAccounts = accounts;
  await expect(refresh()).toBeEnabled();
  await page.reload({ waitUntil: "domcontentloaded" });
  await page.waitForTimeout(1100);
  await expect(page.locator(".wallet-button")).toHaveText("Connect Adena");
  expect(accounts).toBe(beforeDisconnectAccounts);
  checks.push(
    "Disconnect clears persistence and reload never requests the account",
  );
  user = address;
  failures = new Set();
  await expect(refresh()).toBeEnabled();
  await page.getByRole("link", { name: "Borrow", exact: true }).click();
  await expect(refresh()).toBeEnabled();
  await page.locator(".wallet-button").click();
  await expect(page.locator(".wallet-button")).toContainText("g18m7y7");
  await page.locator("#open-collateral").fill("6");
  await page.locator("#open-borrow").fill("3");
  await expect(refresh()).toBeEnabled();
  await expect(open()).toBeEnabled();
  await open().click();
  await expect(page.locator(".transaction-receipt").first()).toContainText(
    "Confirmed at block 300",
  );
  expect(accountReadsAfterTx).toBe(0);
  await expect(page.locator("#open-collateral")).toHaveValue("");
  await page.waitForTimeout(2200);
  expect(polls).toBeGreaterThan(0);
  expect(accountReadsAfterTx).toBe(0);
  advanced = true;
  await expect(
    page.getByRole("heading", { name: "Adjust your trove", exact: true }),
  ).toBeVisible({ timeout: 15000 });
  await expect(row("Your IMD balance")).toContainText("3 IMD");
  await expect(row("Available GNOT")).toContainText("94 GNOT");
  expect(accountReadsAfterTx).toBeGreaterThan(0);
  expect(signs).toBe(1);
  checks.push(
    "Confirmed fixture transaction clears its draft, waits past tx height, then refreshes all reads without another submission",
  );
  revert = true;
  await page.locator("#adjust-amount").fill("1");
  await page
    .getByRole("button", { name: "Confirm adjustment", exact: true })
    .click();
  await expect(page.locator(".transaction-receipt").first()).toContainText(
    "fixture transaction refused",
  );
  await expect(page.locator("#adjust-amount")).toHaveValue("1");
  expect(signs).toBe(2);
  checks.push(
    "Failed fixture transaction preserves unfinished input and does not clear the draft",
  );
  await expect(page.locator(".transaction-receipt").first()).toContainText(hash);
  await expect(page.locator(".transaction-receipt").first().getByRole("link", { name: "View on GnoScan" })).toHaveAttribute("href", /chainId=onyx-1/);
  await page.evaluate(() => Object.defineProperty(navigator, "clipboard", { configurable: true,
    value: { writeText: async (value) => { window.qaCopiedHash = value; } } }));
  await page.locator(".transaction-receipt").first().getByRole("button", { name: "Copy transaction hash" }).click();
  expect(await page.evaluate(() => window.qaCopiedHash)).toBe(hash);
  await expect(refresh()).toBeEnabled();
  await page.reload({ waitUntil: "domcontentloaded" });
  await expect(page.locator(".recent-activity .transaction-receipt")).toHaveCount(2);
  await expect(page.locator(".recent-activity")).toContainText("fixture transaction refused");
  await expect(page.locator(".recent-activity")).toContainText("Confirmed at block 300");
  checks.push("Receipts retain action, amount, failed hash, copy and explorer controls; two entries survive reload for the connected address");
  const noProvider = await context.newPage();
  const beforeMissing = accounts;
  await noProvider.goto(base + "/borrow?instance=demo", {
    waitUntil: "domcontentloaded",
  });
  await expect
    .poll(
      () => noProvider.evaluate(() => localStorage.getItem("imara.wallet.v1")),
      { timeout: 6000 },
    )
    .toBeNull();
  await expect(noProvider.locator(".wallet-button")).toHaveText(
    "Connect Adena",
  );
  await expect(noProvider.getByRole("alert")).toHaveCount(0);
  expect(accounts).toBe(beforeMissing);
  await noProvider.close();
  checks.push(
    "Missing extension on reload waits then clears the flag without a popup or error",
  );
  await expect(refresh()).toBeEnabled();
  await page.close();
  pendingTx = false;
  advanced = false;
  slowPage = await context.newPage();
  slowPage.on("pageerror", (error) => errors.push(String(error)));
  await slowPage.clock.install();
  await slowPage.addInitScript((address) => {
    window.adena = {
      AddEstablish: async () => ({ code: 0, status: "success", data: {} }),
      GetAccount: async () => ({
        code: 0,
        status: "success",
        data: { address, chainId: "onyx-1", coins: "" },
      }),
      DoContract: async () => {
        throw Error("Read-only timer regression");
      },
    };
  }, address);
  let releaseSlow;
  slowSavings = new Promise((resolve) => {
    releaseSlow = resolve;
  });
  try {
    await slowPage.goto(base + "/borrow?instance=demo", {
      waitUntil: "domcontentloaded",
    });
    await slowPage.locator(".wallet-button").click();
    await expect(
      slowPage.locator(".detail-row").filter({ hasText: "Available GNOT" }),
    ).toContainText("100 GNOT");
    await slowPage.locator("#open-collateral").fill("6");
    await slowPage.locator("#open-borrow").fill("3");
    await expect(
      slowPage.getByRole("button", { name: "Open trove", exact: true }),
    ).toBeEnabled();
    const before = slowNativeReads;
    await slowPage.clock.fastForward(61000);
    await new Promise((resolve) => setTimeout(resolve, 150));
    expect(slowNativeReads).toBe(before);
    releaseSlow();
    await expect(
      slowPage.getByRole("button", { name: "Refresh", exact: true }),
    ).toBeEnabled();
    await slowPage.clock.fastForward(60000);
    await expect.poll(() => slowNativeReads).toBe(before + 1);
    await expect(
      slowPage.getByRole("button", { name: "Refresh", exact: true }),
    ).toBeEnabled();
    checks.push(
      "A read pending beyond 60 seconds is never cancelled by automatic refresh; automatic refresh resumes after completion",
    );
  } finally {
    releaseSlow();
    await slowPage.close();
  }
  expect(errors).toEqual([]);
} finally {
  fs.writeFileSync(
    output,
    JSON.stringify(
      {
        at: new Date().toISOString(),
        base,
        engine,
        address,
        checks,
        errors,
        grants,
        accounts,
        fixtureSigningCalls: signs,
        realBroadcasts: 0,
        rpc: "Explicit isolated RPC and wallet fixtures; not on-chain transaction evidence",
      },
      null,
      2,
    ) + "\n",
  );
  await browser.close();
}
console.log(
  "PASS: " + checks.length + " scenarios; " + engine + "; zero real broadcasts",
);
