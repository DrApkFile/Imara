import { chromium, expect } from "@playwright/test";
import fs from "node:fs";
const base = process.env.IMARA_WEB_URL ?? "https://imara-omega.vercel.app";
const browser = await chromium.launch({
  executablePath:
    process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE ?? "/usr/bin/chromium",
});
const page = await browser.newPage({ viewport: { width: 1440, height: 1120 } });
const requests = [],
  errors = [];
page.on("pageerror", (error) => errors.push(String(error)));
page.on("requestfinished", (request) => {
  if (!request.url().includes("rpc.onyx.testnets.gno.land")) return;
  const url = new URL(request.url());
  requests.push({
    path: url.searchParams.get("path") ?? url.pathname,
    expression: Buffer.from(
      (url.searchParams.get("data") ?? "").replace(/^0x/, ""),
      "hex",
    ).toString(),
    milliseconds: request.timing().responseEnd,
  });
});
page.on("requestfailed", (request) => {
  if (request.url().includes("rpc.onyx.testnets.gno.land"))
    requests.push({
      url: request.url(),
      failure: request.failure()?.errorText,
    });
});
try {
  await page.goto(base + "/borrow", {
    waitUntil: "domcontentloaded",
    timeout: 60000,
  });
  await expect(page.locator(".workspace-meta")).not.toContainText(
    "reading chain…",
    { timeout: 60000 },
  );
  await expect(
    page.getByText("Adena not detected.", { exact: false }),
  ).toHaveCount(0);
  const unreachable = await page.locator(".connection-error").isVisible();
  if (unreachable)
    await expect(
      page.getByText("Frozen: price unavailable", { exact: true }),
    ).toHaveCount(0);
  await page.screenshot({
    path: "../evidence/web/connection-live-hosted.png",
    fullPage: true,
  });
  expect(errors).toEqual([]);
  fs.writeFileSync(
    "../evidence/web/connection-live-hosted.json",
    JSON.stringify(
      {
        at: new Date().toISOString(),
        base,
        mockedRPC: false,
        broadcasts: 0,
        unreachable,
        status: await page.locator(".workspace-meta").innerText(),
        notices: await page.locator(".frozen-banner").allTextContents(),
        requests,
        errors,
      },
      null,
      2,
    ) + "\n",
  );
  console.log(
    "PASS: unmodified hosted Live reads; no wallet error on mount; connectivity failures never claim Frozen.",
  );
} finally {
  await browser.close();
}
