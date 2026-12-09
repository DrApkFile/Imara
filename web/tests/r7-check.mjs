import { chromium, expect } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const out = fileURLToPath(new URL("../../evidence/web/", import.meta.url));
const base = process.env.IMARA_WEB_URL ?? "http://127.0.0.1:5173";
const address = "g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh";
const storageKey = "imara.start-here.dismissed.v1";
const browser = await chromium.launch({
  executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE,
});
const errors = [],
  captures = [],
  checks = [];
let broadcasts = 0;
let complete = false;
const context = await browser.newContext({
  viewport: { width: 1440, height: 1120 },
  permissions: ["clipboard-read", "clipboard-write"],
});
await context.exposeFunction("unexpectedBroadcast", () => {
  broadcasts++;
});
await context.addInitScript((address) => {
  window.adena = {
    AddEstablish: async () => ({ code: 0, status: "success", data: {} }),
    GetAccount: async () => ({
      code: 0,
      status: "success",
      data: { address, chainId: "onyx-1", coins: "" },
    }),
    DoContract: async () => {
      await window.unexpectedBroadcast();
      throw Error("Read-only QA: no signing or broadcasts");
    },
  };
}, address);
const page = await context.newPage();
page.on("pageerror", (error) => errors.push(String(error)));
async function ready() {
  await expect(page.getByText("reading chain…", { exact: false })).toHaveCount(
    0,
    { timeout: 60000 },
  );
  await expect(page.getByText("Reading your position from Onyx…")).toHaveCount(
    0,
    { timeout: 60000 },
  );
  await page.evaluate(() => document.fonts.ready);
}
async function capture(filename, metadata = {}) {
  await page.screenshot({ path: path.join(out, filename), fullPage: true });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
    filename + " overflow",
  ).toBe(true);
  captures.push({ filename, at: new Date().toISOString(), ...metadata });
}
async function navigate(name) {
  const menu = page.getByRole("button", {
    name: "Open navigation",
    exact: true,
  });
  if (await menu.isVisible()) await menu.click();
  await page.getByRole("link", { name, exact: true }).click();
}
try {
  await page.goto(base + "/borrow", { waitUntil: "domcontentloaded" });
  await ready();
  await expect(
    page.getByText(
      "Lock GNOT, mint IMD — a dollar-pegged stablecoin on Gno.land.",
    ),
  ).toBeVisible();
  await expect(page.locator(".breadcrumb")).toHaveText("Borrow");
  await expect(page.getByRole("region", { name: "Start here" })).toBeVisible();
  expect(await page.locator(".start-here li").count()).toBe(4);
  await capture("initial-live-borrow.png", { disconnected: true });
  const cheapDemo = page.getByRole("button", { name: "Switch to Demo" });
  if (await cheapDemo.isVisible()) {
    await cheapDemo.click();
    await ready();
    await expect(
      page.getByRole("button", { name: "Demo", exact: true }),
    ).toHaveAttribute("aria-pressed", "true");
    checks.push("Live minimum above 50 GNOT offers a working Demo shortcut");
  }
  await page
    .getByRole("link", { name: "Earn in Savings", exact: true })
    .click();
  await ready();
  await expect(page.locator("#savings")).toBeVisible();
  expect(new URL(page.url()).hash).toBe("#savings");
  await page.getByRole("button", { name: "Dismiss Start here" }).click();
  await page.reload();
  await ready();
  await expect(page.locator(".start-here")).toHaveCount(0);
  await page.evaluate((key) => localStorage.removeItem(key), storageKey);
  await page.goto(base + "/borrow");
  await ready();
  await expect(page.locator(".start-here")).toBeVisible();
  checks.push(
    "Onboarding links and savings deep link; dismissal persists across reload",
  );

  await page.locator(".wallet-button").click();
  await ready();
  await expect(
    page.getByRole("heading", { name: "Adjust your trove" }),
  ).toBeVisible();
  await expect(page.locator(".form-hint")).toHaveCount(0);
  await page.locator("#adjust-amount").fill("0.0000001");
  await expect(page.locator(".form-hint")).toContainText(
    "valid positive amount",
  );
  await page.locator("#adjust-action").selectOption("Repay");
  await expect(page.locator(".form-hint")).toHaveCount(0);
  checks.push(
    "Untouched adjustment has no error; editing validates; action change resets validation",
  );
  await page.locator(".wallet-button").click();
  await expect(page.getByText("GNOT balance", { exact: true })).toBeVisible();
  await expect(page.getByText("IMD balance", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Copy address", exact: true }).click();
  await expect(page.getByText("Address copied", { exact: true })).toBeVisible();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(
    address,
  );
  await capture("wallet-dropdown.png");
  await page.keyboard.press("Escape");
  await expect(page.locator(".wallet-dropdown")).toHaveCount(0);
  await page.locator(".wallet-button").click();
  await page.getByRole("button", { name: "Disconnect", exact: true }).click();
  await expect(page.locator(".wallet-button")).toHaveText("Connect Adena");
  await ready();
  await page.locator(".wallet-button").click();
  await ready();
  checks.push("Wallet balances, clipboard, Escape and disconnect work");

  for (const viewport of ["desktop", "mobile"]) {
    await page.setViewportSize(
      viewport === "desktop"
        ? { width: 1440, height: 1120 }
        : { width: 390, height: 844 },
    );
    for (const instance of ["live", "demo"]) {
      await page
        .getByRole("button", {
          name: instance === "live" ? "Live" : "Demo",
          exact: true,
        })
        .click();
      await ready();
      for (const name of ["Borrow", "Earn", "Redeem", "System"]) {
        await navigate(name);
        await ready();
        await expect(page.getByRole("alert")).toHaveCount(0);
        if (name === "Borrow")
          await expect(page.locator(".form-hint")).toHaveCount(0);
        if (name === "Earn") {
          await expect(page.locator("#sp-amount")).toHaveValue("");
          await expect(page.locator("#savings-amount")).toHaveValue("");
          await expect(page.locator(".rate-note")).toContainText(
            "Realised, not a promise",
          );
          const value = await page
            .locator(".detail-row")
            .filter({ hasText: "Realised annualised rate" })
            .locator("strong")
            .innerText();
          expect(value === "—" || /^\d+(?:\.\d+)?%$/.test(value)).toBe(true);
        }
        const frozen = await page.locator(".frozen-banner").isVisible();
        const prefix = viewport === "mobile" ? "mobile-" : "";
        await capture(prefix + instance + "-" + name.toLowerCase() + ".png", {
          viewport,
          instance,
          page: name,
          frozen,
        });
        if (frozen)
          await capture(
            prefix + "frozen-" + instance + "-" + name.toLowerCase() + ".png",
            { viewport, instance, actualOracleUnavailable: true },
          );
        if (viewport === "desktop") {
          const bg = await page.locator(".app-shell").evaluate((node) => ({
            height: node.getBoundingClientRect().height,
            document: document.documentElement.scrollHeight,
            gradient: getComputedStyle(node).backgroundImage,
          }));
          expect(Math.ceil(bg.height)).toBeGreaterThanOrEqual(bg.document);
          expect(bg.gradient).toContain("linear-gradient");
        }
      }
    }
  }
  await page.locator(".wallet-button").click();
  await capture("mobile-wallet-dropdown.png");
  await page.keyboard.press("Escape");
  checks.push(
    "All four pages at 1440px and 390px; honest rate; no overflow; full-height sidebar background",
  );
  await page.setViewportSize({ width: 1440, height: 1120 });
  await page.route("https://rpc.onyx.testnets.gno.land/**", (route) =>
    route.abort("failed"),
  );
  await page.getByRole("button", { name: "Refresh", exact: true }).click();
  await ready();
  await expect(page.locator(".frozen-banner")).toBeVisible();
  await expect(page.getByRole("alert").first()).toBeVisible();
  await navigate("Borrow");
  await expect(
    page
      .locator("main")
      .getByRole("button", { name: "Open trove", exact: true }),
  ).toBeDisabled();
  await capture("rpc-error-state.png", { inducedRpcOutage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await capture("mobile-rpc-error-state.png", { inducedRpcOutage: true });
  checks.push("RPC outage is explicit and disables actions");
  const blocked = await browser.newContext();
  await blocked.addInitScript(() => {
    Storage.prototype.getItem = () => {
      throw new DOMException("Storage blocked", "SecurityError");
    };
    Storage.prototype.setItem = () => {
      throw new DOMException("Storage blocked", "SecurityError");
    };
  });
  const blockedPage = await blocked.newPage();
  blockedPage.on("pageerror", (error) => errors.push(String(error)));
  await blockedPage.goto(base + "/borrow");
  await expect(blockedPage.locator(".start-here")).toBeVisible();
  await blockedPage.getByRole("button", { name: "Dismiss Start here" }).click();
  await expect(blockedPage.locator(".start-here")).toHaveCount(0);
  await blocked.close();
  checks.push("Blocked localStorage reads and writes do not break onboarding");
  expect(errors).toEqual([]);
  expect(broadcasts).toBe(0);
  complete = true;
} finally {
  fs.writeFileSync(
    path.join(out, "r7-browser-check.json"),
    JSON.stringify(
      {
        at: new Date().toISOString(),
        complete,
        base,
        wallet:
          "Read-only public-address shim; no keys; real Onyx RPC data; DoContract always refuses",
        broadcasts,
        errors,
        checks,
        captures,
      },
      null,
      2,
    ) + "\n",
  );
  await browser.close();
}
console.log(
  "PASS: " +
    checks.length +
    " browser checks; " +
    captures.length +
    " screenshots; zero broadcasts.",
);
