import { chromium, firefox, webkit, expect } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const base = process.env.IMARA_WEB_URL ?? "http://127.0.0.1:4173";
const output = process.env.IMARA_CHECK_OUTPUT ?? "../evidence/web-resilience/browser-fixtures";
fs.mkdirSync(output, { recursive: true });
const engine = process.env.IMARA_BROWSER ?? "chromium";
const browserType = { chromium, firefox, webkit }[engine];
if (!browserType) throw Error("Unknown browser engine");
const executablePath = engine === "chromium" ? "/usr/bin/chromium" : engine === "webkit" ? process.env.PLAYWRIGHT_WEBKIT_EXECUTABLE : undefined;
const browser = await browserType.launch(executablePath ? { executablePath } : {});
const page = await browser.newPage({ viewport: { width: 1440, height: 1120 } });
const errors = [], checks = [];
const collateral = () => page.locator(".metrics-grid .stat").filter({ hasText: "Collateral locked" }).locator("strong");
let mode = "healthy", primary = 0, backup = 0, backupQueries = 0, signing = 0;
page.on("pageerror", error => errors.push(String(error)));
const address = "g18m7y7a9kdq08k07pcv9jfa7p8s24jk4ha54yrf";
await page.exposeFunction("signingAttempt", () => { signing++; throw Error("No signing in this read-only browser test"); });
await page.addInitScript(address => {
  window.adena = {
    AddEstablish: async () => ({ code: 0, status: "success" }),
    GetAccount: async () => ({ code: 0, status: "success", data: { address, coins: "1000000000ugnot", chainId: "onyx-1" } }),
    DoContract: async () => window.signingAttempt(),
  };
}, address);
const params = "MCR bps: 15000 borrow fee bps: 50 redemption fee bps: 50 reserve micro-IMD: 500000 minimum net debt (micro-IMD): 2000000 UnallocatedRedemptionFees (ugnot): 0";
const home = "Total collateral (ugnot): 100000000 debt (micro-IMD): 2510000 troves: 1 Native custody (ugnot): 100000000 assigned: 100000000 protocol dust and unsolicited transfers: 0 SP deposits (micro-IMD): 0";
const savings = "Vault assets (micro-IMD): 0 shares: 0 virtual assets and shares: 1000000 Share price (micro-IMD per 1e6 shares, including virtual offset): 1000000 Total fees to savers (micro-IMD): 0 Realised annualised rate since launch: not enough history. Estimate:";
await page.route("**/mainnet-rpc/**", route => route.fulfill({ json: { result: {} } }));
await page.route("**/api/position?**", route => route.fulfill({ body: `# Imara\nOwner: ${address}\nCollateral (ugnot): 0; debt (micro-IMD): 0\nIMD needed to close (micro-IMD): 0; owner's IMD balance (micro-IMD): 3000000\n` }));
await page.route(/\/rpc(?:-backup)?\//, async route => {
  const url = new URL(route.request().url());
  const secondary = url.pathname.startsWith("/rpc-backup/");
  if (secondary) backup++; else primary++;
  if (mode === "outage" || (!secondary && ["failover", "wrong-backup"].includes(mode))) return route.abort("failed");
  if (url.pathname.endsWith("/status")) return route.fulfill({ json: { result: {
    node_info: { network: mode === "wrong-backup" ? "gnoland-1" : "onyx-1" },
    sync_info: { catching_up: false, latest_block_height: mode === "recovered" ? "1100" : "1000", latest_block_time: new Date().toISOString() },
  } } });
  if (secondary) backupQueries++;
  const expression = Buffer.from((url.searchParams.get("data") ?? "").replace(/^0x/, ""), "hex").toString();
  let text = "(0 uint64)";
  if (expression.endsWith(":params")) text = params;
  else if (expression.endsWith(":troves")) text = "Troves (ascending NICR)";
  else if (expression.endsWith(":savings")) text = savings;
  else if (expression.endsWith(":")) text = home;
  else if (expression.includes("OraclePrice()")) text = `(100000000 uint64)\n(${mode === "frozen" ? "false" : "true"} bool)\n("DEMO DemoFeed; set at height 995" string)`;
  else if (expression.endsWith("DemoPriceMaxAgeBlocks")) text = "(900 int64)";
  else if (expression.includes("GetTrove")) text = "(0 uint64)\n(0 uint64)";
  else if ((url.searchParams.get("path") ?? "").includes("bank/balances")) text = '"1000000000ugnot"';
  else if (expression.includes("BalanceOf")) text = "(3000000 uint64)";
  else if (expression.includes("TotalSupply")) text = "(2510000 uint64)";
  return route.fulfill({ json: { result: { response: { ResponseBase: { Data: Buffer.from(text).toString("base64"), Error: null } } } } });
});
let failure = null;
try {
  await page.goto(base + "/system?instance=demo", { waitUntil: "domcontentloaded" });
  await expect(page.locator(".workspace-meta")).toContainText("DemoFeed · price available");
  await expect(collateral()).toHaveText("100 GNOT", { timeout: 15000 });
  checks.push("Initial successful reads display verified fixture values");
  mode = "failover";
  await page.locator(".workspace-meta").getByRole("button", { name: "Refresh", exact: true }).click();
  await expect(page.locator(".rpc-source")).toContainText("ITRocket");
  await expect(page.locator(".workspace-meta")).toContainText("DemoFeed · price available");
  checks.push("Primary failure falls back to a verified secondary chain");
  await page.screenshot({ path: path.join(output, "secondary-rpc-fixture.png"), fullPage: true });
  mode = "outage";
  await page.locator(".workspace-meta").getByRole("button", { name: "Refresh", exact: true }).click();
  await expect(page.locator(".refreshing-note")).toContainText("Showing saved values");
  await expect(collateral()).toHaveText("100 GNOT", { timeout: 15000 });
  await expect(page.locator(".connection-error")).toHaveCount(0);
  checks.push("An outage retains last good totals and shows refreshing without an error banner");
  await page.screenshot({ path: path.join(output, "cached-outage-fixture.png"), fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: path.join(output, "cached-outage-mobile-fixture.png"), fullPage: true });
  await page.setViewportSize({ width: 1440, height: 1120 });
  await page.reload({ waitUntil: "domcontentloaded" });
  await expect(collateral()).toHaveText("100 GNOT", { timeout: 15000 });
  await expect(page.locator(".refreshing-note")).toContainText("block 1000");
  checks.push("Reload restores scoped saved values with their historical block");
  await page.getByRole("button", { name: "Testnet", exact: true }).click();
  await expect(page.locator(".workspace-meta")).toContainText("Clarion");
  await expect(collateral()).not.toHaveText("100 GNOT");
  checks.push("Live never inherits Demo's stored values");
  await page.getByRole("button", { name: "Demo", exact: true }).click();
  await expect(collateral()).toHaveText("100 GNOT", { timeout: 15000 });
  mode = "recovered";
  await page.locator(".workspace-meta").getByRole("button", { name: "Refresh", exact: true }).click();
  await expect(page.locator(".workspace-meta")).toContainText("DemoFeed · price available");
  await expect(page.locator(".refreshing-note")).toHaveCount(0);
  checks.push("Fresh recovery replaces saved values and clears the refresh note");
  await page.getByRole("link", { name: "Borrow", exact: true }).click();
  await page.getByRole("button", { name: "Connect Adena", exact: true }).first().click();
  await page.getByLabel("Your collateral").fill("6");
  await page.getByLabel("You borrow").fill("3");
  await expect(page.getByRole("button", { name: "Open trove", exact: true })).toBeEnabled();
  mode = "outage";
  await page.locator(".workspace-meta").getByRole("button", { name: "Refresh", exact: true }).click();
  await expect(page.getByRole("button", { name: "Open trove", exact: true })).toBeDisabled();
  await expect(page.locator(".refreshing-note")).toBeVisible();
  checks.push("Saved account and price values never enable a transaction");
  mode = "frozen";
  await page.locator(".workspace-meta").getByRole("button", { name: "Refresh", exact: true }).click();
  await expect(page.locator(".frozen-banner strong")).toHaveText("Frozen: price unavailable");
  await expect(page.locator(".workspace-meta")).toContainText("price unavailable");
  checks.push("A verified unavailable oracle remains genuinely frozen");
  mode = "outage";
  await page.locator(".workspace-meta").getByRole("button", { name: "Refresh", exact: true }).click();
  await expect(page.locator(".frozen-banner")).toHaveCount(0);
  await expect(page.locator(".refreshing-note")).toBeVisible();
  checks.push("A cached frozen result is not presented as a newly verified freeze during an outage");
  expect(signing).toBe(0); expect(errors).toEqual([]);
  console.log("PASS: " + checks.length + " resilience scenarios; isolated RPC fixtures; zero transactions.");
} catch (error) {
  failure = String(error); console.error(await page.locator("main").innerText()); await page.screenshot({ path: path.join(output, "failed-fixture.png"), fullPage: true }); throw error;
} finally {
  fs.writeFileSync(path.join(output, "results.json"), JSON.stringify({ at: new Date().toISOString(), base, engine, checks, errors, failure,
    primaryRequests: primary, backupRequests: backup, backupQueries, signing, realBroadcasts: 0, fixtures: "All RPC/account/wallet responses are isolated fixtures, not chain evidence" }, null, 2) + "\n");
  await browser.close();
}
