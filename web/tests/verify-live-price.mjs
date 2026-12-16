import { chromium, expect } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const origin = process.env.IMARA_WEB_URL ?? "https://imara-omega.vercel.app";
const output =
  process.env.IMARA_PRICE_OUTPUT ??
  fileURLToPath(
    new URL("../../evidence/attester-start-forward", import.meta.url),
  );
fs.mkdirSync(output, { recursive: true });
const browser = await chromium.launch({
  executablePath:
    process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE ?? "/usr/bin/chromium",
});
const errors = [],
  observations = [];
const page = await browser.newPage({ viewport: { width: 1440, height: 1120 } });
page.on("pageerror", (error) => errors.push(String(error)));
let failure = null;
async function capture(name, viewport) {
  await page.screenshot({ path: path.join(output, name), fullPage: true });
  observations.push({
    at: new Date().toISOString(),
    url: page.url(),
    viewport,
    screenshot: name,
    text: await page.locator("main").innerText(),
  });
}
try {
  await page.goto(origin + "/system?instance=live", {
    waitUntil: "domcontentloaded",
    timeout: 60000,
  });
  await expect(
    page.getByRole("button", { name: "Testnet", exact: true }),
  ).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator(".workspace-meta")).toContainText(
    "Clarion · price available",
    { timeout: 90000 },
  );
  await expect
    .poll(
      async () => {
        const text = await page
          .locator(".detail-row")
          .filter({ hasText: "Fresh samples" })
          .innerText();
        const samples = text.match(/(\d+)\s*\/\s*(\d+)\s+required/);
        return (
          !!samples && Number(samples[1]) >= Math.max(3, Number(samples[2]))
        );
      },
      { timeout: 60000 },
    )
    .toBe(true);
  await expect(
    page.locator(".detail-row").filter({ hasText: "Freshness window" }),
  ).toContainText("900 blocks");
  await expect(
    page.getByText("Frozen: price unavailable", { exact: true }),
  ).toHaveCount(0);
  await expect(page.locator(".connection-error")).toHaveCount(0);
  await page.evaluate(() => document.fonts.ready);
  await capture("live-price-vercel-system-desktop.png", "1440x1120");
  await page.getByRole("link", { name: "Borrow", exact: true }).click();
  await capture("live-price-vercel-borrow-desktop.png", "1440x1120");
  await page.setViewportSize({ width: 390, height: 844 });
  await capture("live-price-vercel-borrow-mobile.png", "390x844");
  expect(errors).toEqual([]);
  console.log(await page.locator("footer").innerText());
  console.log(
    "Verified public Live price and fresh quorum; screenshots: " +
      observations.map((x) => x.screenshot).join(", "),
  );
} catch (error) {
  failure = String(error);
  try {
    await capture(
      "live-price-vercel-verification-failed.png",
      "current viewport",
    );
  } catch {
    /* Preserve the original failure. */
  }
  throw error;
} finally {
  fs.writeFileSync(
    path.join(output, "vercel-live-price.json"),
    JSON.stringify(
      {
        at: new Date().toISOString(),
        origin,
        realRPC: true,
        walletConnected: false,
        errors,
        failure,
        observations,
      },
      null,
      2,
    ) + "\n",
  );
  await browser.close();
}
