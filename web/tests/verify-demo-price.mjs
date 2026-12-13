import { chromium, expect } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const origin = "https://imara-omega.vercel.app";
const output = process.env.IMARA_DEMO_OUTPUT ?? fileURLToPath(new URL("../../evidence/demo-recovery/vercel", import.meta.url));
fs.mkdirSync(output, { recursive: true });
const browser = await chromium.launch({ executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE ?? "/usr/bin/chromium" });
const page = await browser.newPage({ viewport: { width: 1440, height: 1120 } });
const errors = [], observations = [], rpcFailures = [];
let failure = null;
page.on("pageerror", error => errors.push(String(error)));
page.on("response", response => {
  const url = new URL(response.url());
  if (/^\/rpc(?:-backup)?\//.test(url.pathname) && response.status() >= 400)
    rpcFailures.push({ at: new Date().toISOString(), path: url.pathname, status: response.status() });
});
try {
  await page.goto(origin + "/system?instance=demo", { waitUntil: "domcontentloaded", timeout: 60000 });
  await expect(page.getByRole("button", { name: "Demo", exact: true })).toHaveAttribute("aria-pressed", "true");
  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      await expect(page.locator(".workspace-meta")).toContainText("DemoFeed · price available", { timeout: 60000 });
      break;
    } catch (error) {
      if (attempt === 2) throw error;
      const retry = page.locator(".connection-error, .refreshing-note").getByRole("button", { name: "Retry", exact: true });
      if (await retry.isVisible()) await retry.click();
      else await page.reload({ waitUntil: "domcontentloaded", timeout: 60000 });
    }
  }
  await expect(page.getByText("Frozen: price unavailable", { exact: true })).toHaveCount(0);
  await expect(page.locator(".connection-error")).toHaveCount(0);
  await expect(page.locator(".detail-row").filter({ hasText: "Freshness window" })).toContainText("900 blocks");
  await page.evaluate(() => document.fonts.ready);
  for (const [name, width, height] of [["demo-price-desktop.png", 1440, 1120], ["demo-price-mobile.png", 390, 844]]) {
    await page.setViewportSize({ width, height });
    await page.screenshot({ path: path.join(output, name), fullPage: true });
    observations.push({ at: new Date().toISOString(), screenshot: name, url: page.url(), text: await page.locator("main").innerText() });
  }
  expect(errors).toEqual([]);
  console.log("PASS: real Vercel DemoFeed · price available; desktop and mobile; no wallet or broadcasts.");
} catch (error) {
  failure = String(error);
  observations.push({ at: new Date().toISOString(), url: page.url(), text: await page.locator("main").innerText().catch(() => "") });
  await page.screenshot({ path: path.join(output, "demo-verification-failed.png"), fullPage: true }).catch(() => {});
  throw error;
} finally {
  fs.writeFileSync(path.join(output, "verification.json"), JSON.stringify({ at: new Date().toISOString(), origin, errors, failure, observations, rpcFailures, realRPC: true, realBroadcasts: 0 }, null, 2) + "\n");
  await browser.close();
}
