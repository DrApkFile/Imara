import { chromium, firefox, webkit, expect } from "@playwright/test";
import fs from "node:fs";
const base = process.env.IMARA_WEB_URL ?? "http://127.0.0.1:5173";
const output =
  process.env.IMARA_CHECK_OUTPUT ?? "../evidence/web/connection-browser.json";
const engine = process.env.IMARA_BROWSER ?? "chromium";
const browserType = { chromium, firefox, webkit }[engine];
if (!browserType) throw Error("Unknown browser engine: " + engine);
const browser = await browserType.launch(
  engine === "chromium"
    ? {
        executablePath:
          process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE ?? "/usr/bin/chromium",
      }
    : {},
);
const errors = [],
  checks = [];
let mode = "available",
  calls = 0,
  connections = 0;
const page = await browser.newPage();
page.on("pageerror", (error) => errors.push(String(error)));
await page.exposeFunction("connected", () => {
  connections++;
});
const params =
  "MCR bps: 15000 borrow fee bps: 50 redemption fee bps: 50 reserve micro-IMD: 500000 minimum net debt (micro-IMD): 2000000 UnallocatedRedemptionFees (ugnot): 0";
const home =
  "Total collateral (ugnot): 0 debt (micro-IMD): 0 troves: 0 Native custody (ugnot): 0 assigned: 0 protocol dust and unsolicited transfers: 0 SP deposits (micro-IMD): 0";
const savings =
  "Vault assets (micro-IMD): 0 shares: 0 virtual assets and shares: 1000000 Share price (micro-IMD per 1e6 shares, including virtual offset): 1000000 Total fees to savers (micro-IMD): 0 Realised annualised rate since launch: not enough history. Estimate:";
await page.route("**/mainnet-rpc/**", route => route.fulfill({ json: { result: {} } }));
await page.route(/\/rpc(?:-backup)?\//, async (route) => {
  calls++;
  if (mode === "unreachable") return route.abort("failed");
  const url = new URL(route.request().url());
  const expression = Buffer.from(
    (url.searchParams.get("data") ?? "").replace(/^0x/, ""),
    "hex",
  ).toString();
  let text;
  if (url.pathname.endsWith("/status"))
    return route.fulfill({
      json: {
        result: {
          node_info: {
            network: mode === "wrong-network" ? "wrong-chain" : "onyx-1",
          },
          sync_info: {
            catching_up:
              mode === "syncing"
                ? true
                : mode === "string-false"
                  ? "false"
                  : false,
            latest_block_height: "123",
            latest_block_time: new Date().toISOString(),
          },
        },
      },
    });
  if (expression.endsWith(":params")) text = params;
  else if (expression.endsWith(":troves")) text = "Troves (ascending NICR)";
  else if (expression.endsWith(":savings")) text = savings;
  else if (expression.endsWith(":")) text = home;
  else if (expression.includes("OraclePrice()"))
    text = `(100000000 uint64)\n(${mode === "frozen" ? "false" : "true"} bool)\n("test fixture" string)`;
  else if (expression.includes("GetParams()")) text = "(900 int64),(3 int)";
  else if (expression.includes("GetSubmissions")) text = "";
  else if (expression.includes("GetTrove")) text = "(0 uint64),(0 uint64)";
  else if ((url.searchParams.get("path") ?? "").includes("bank/balances"))
    text = "";
  else text = "(0 uint64)";
  await route.fulfill({
    json: {
      result: {
        response: {
          ResponseBase: { Data: Buffer.from(text).toString("base64") },
        },
      },
    },
  });
});
try {
  await page.goto(base + "/borrow", { waitUntil: "domcontentloaded" });
  await expect(page.locator(".workspace-meta")).toContainText(
    "price available",
    { timeout: 15000 },
  );
  await expect(page.getByRole("alert")).toHaveCount(0);
  expect(connections).toBe(0);
  checks.push("No wallet access or error on mount; price OK state");
  await page.locator(".wallet-button").click();
  await expect(page.getByRole("alert")).toContainText(
    "Adena isn't available in this tab. If it is installed and enabled, its browser extension may have failed to start. Reload the tab or check Adena's extension errors.",
    { timeout: 10000 },
  );
  checks.push(
    "Missing provider produces site-access guidance only after clicking Connect",
  );
  await page.locator(".wallet-button").click();
  await page.evaluate(() => {
    setTimeout(() => {
      window.adena = {
        AddEstablish: async () => {
          await window.connected();
          return { code: 0, status: "success" };
        },
        GetAccount: async () => ({
          code: 0,
          status: "success",
          data: {
            address: "g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh",
            chainId: "onyx-1",
            coins: "",
          },
        }),
        DoContract: async () => {
          throw Error("Read-only QA: signing forbidden");
        },
      };
    }, 1400);
  });
  await expect(page.locator(".wallet-button")).toContainText("g1t8yrk", {
    timeout: 10000,
  });
  await expect(page.getByRole("alert")).toHaveCount(0);
  expect(connections).toBe(1);
  checks.push(
    "Provider injected 1.4 seconds after click connects successfully",
  );
  await expect(
    page.getByRole("button", { name: "Refresh", exact: true }),
  ).toBeEnabled();
  mode = "unreachable";
  const before = calls;
  await page.getByRole("button", { name: "Refresh", exact: true }).click();
  await expect(page.locator(".refreshing-note")).toContainText(
    "Refreshing Onyx data",
    { timeout: 15000 },
  );
  await expect(page.locator(".refreshing-note")).toContainText("block 123");
  await expect(
    page.getByText("Frozen: price unavailable", { exact: true }),
  ).toHaveCount(0);
  await expect.poll(() => calls - before, { timeout: 15000 }).toBeGreaterThan(3);
  checks.push(
    "RPC failure retries and retains a labelled block-123 snapshot while refreshing",
  );
  mode = "frozen";
  await page.getByRole("button", { name: "Retry", exact: true }).click();
  await expect(
    page.getByText("Frozen: price unavailable", { exact: true }),
  ).toBeVisible();
  await expect(page.locator(".refreshing-note")).toHaveCount(0);
  checks.push(
    "Retry recovers connectivity and correctly identifies true oracle freeze",
  );
  await expect(
    page.getByRole("button", { name: "Refresh", exact: true }),
  ).toBeEnabled();
  mode = "available";
  await page.getByRole("button", { name: "Refresh", exact: true }).click();
  await expect(page.locator(".workspace-meta")).toContainText(
    "price available",
  );
  await expect(page.locator(".frozen-banner")).toHaveCount(0);
  checks.push("Fresh positive price clears frozen state");
  await expect(
    page.getByRole("button", { name: "Refresh", exact: true }),
  ).toBeEnabled();
  mode = "syncing";
  await page.getByRole("button", { name: "Refresh", exact: true }).click();
  await expect(
    page.getByText("Refreshing Onyx data…", { exact: true }),
  ).toBeVisible();
  await expect(page.locator(".refreshing-note")).toContainText("block 123");
  checks.push("Syncing node is identified separately from an unreachable node");
  mode = "wrong-network";
  await page.getByRole("button", { name: "Retry", exact: true }).click();
  await expect(page.locator(".refreshing-note")).toContainText(
    "expected onyx-1, received wrong-chain",
  );
  checks.push("Wrong network names the expected and actual chains");
  mode = "string-false";
  await page.getByRole("button", { name: "Retry", exact: true }).click();
  await expect(page.locator(".workspace-meta")).toContainText(
    "price available",
  );
  await expect(page.locator(".refreshing-note")).toHaveCount(0);
  checks.push(
    "Explicit string false sync status is accepted without a false alarm",
  );
  expect(errors).toEqual([]);
} finally {
  fs.writeFileSync(
    output,
    JSON.stringify(
      {
        at: new Date().toISOString(),
        base,
        engine,
        checks,
        errors,
        connections,
        calls,
        broadcasts: 0,
        rpc: "Isolated explicit test fixtures; these numbers are not on-chain evidence",
      },
      null,
      2,
    ) + "\n",
  );
  await browser.close();
}
console.log(
  `PASS: ${checks.length} browser scenarios against ${base}; zero broadcasts`,
);
