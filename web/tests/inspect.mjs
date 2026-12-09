import { chromium } from "@playwright/test";
import fs from "node:fs";
const executablePath = process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE;
const browser = await chromium.launch({
  headless: true,
  ...(executablePath ? { executablePath } : {}),
});
const page = await browser.newPage({
  viewport: { width: 1440, height: 1100 },
  deviceScaleFactor: 1,
});
const errors = [];
page.on("pageerror", (e) => errors.push(String(e)));
await page.goto("http://127.0.0.1:5173/borrow", {
  waitUntil: "domcontentloaded",
  timeout: 60000,
});
await page.waitForTimeout(25000);
fs.writeFileSync(
  "../evidence/web/initial-inspection.json",
  JSON.stringify(
    { text: await page.locator("main").innerText(), errors },
    null,
    2,
  ) + "\n",
);
await page.screenshot({
  path: "../evidence/web/initial-live-borrow.png",
  fullPage: true,
});
await browser.close();
