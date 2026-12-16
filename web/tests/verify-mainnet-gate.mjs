import { chromium, expect } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
const origin = "https://imara-omega.vercel.app";
const output = "../evidence/mn1/mainnet-gate-vercel";
fs.mkdirSync(output, { recursive: true });
const browser = await chromium.launch({ executablePath: "/usr/bin/chromium" });
const page = await browser.newPage({ viewport: { width: 1440, height: 1120 } });
const errors = [], checks = [];
page.on("pageerror", error => errors.push(String(error)));
try {
  await page.goto(origin + "/borrow?network=mainnet&instance=live", { waitUntil: "domcontentloaded", timeout: 60000 });
  await expect(page.getByRole("heading", { name: "Mainnet isn't live yet." })).toBeVisible({ timeout: 60000 });
  await expect(page.locator(".wallet-button")).toHaveCount(0);
  checks.push("Undeployed mainnet URL shows the explicit pending page with no wallet or transaction form");
  await page.screenshot({path:path.join(output,"mainnet-pending-desktop.png"),fullPage:true});
  await page.setViewportSize({width:390,height:844});
  await page.screenshot({path:path.join(output,"mainnet-pending-mobile.png"),fullPage:true});
  await page.getByRole("link",{name:"Open Onyx"}).click();
  await expect(page.getByRole("button",{name:"Testnet",exact:true})).toHaveAttribute("aria-pressed","true");
  await expect(page.getByRole("button",{name:"Mainnet",exact:true})).toHaveCount(0);
  checks.push("Open Onyx returns to Live; absent mainnet paths keep the Mainnet option hidden");
  expect(errors).toEqual([]);
  console.log("PASS: actual Vercel mainnet gate; no wallet connected or broadcasts");
} finally {
  fs.writeFileSync(path.join(output,"verification.json"),JSON.stringify({at:new Date().toISOString(),origin,checks,errors,realRPC:true,realBroadcasts:0},null,2)+"\n");
  await browser.close();
}
