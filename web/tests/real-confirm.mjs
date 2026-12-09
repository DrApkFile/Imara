import { chromium, expect } from "@playwright/test";
import fs from "node:fs";
const executablePath = process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE;
const browser = await chromium.launch({
  headless: true,
  ...(executablePath ? { executablePath } : {}),
});
const page = await browser.newPage();
try {
  await page.goto("http://127.0.0.1:5173/borrow", {
    waitUntil: "domcontentloaded",
    timeout: 60000,
  });
  const result = await page.evaluate(async () => {
    const chain = await import("/src/chain.ts");
    const hash = "o+YBf1zk23Rau5lH40xpSHYR05D0qhs4JpoUekXrj3A=";
    return {
      height: await chain.confirmTransaction(hash),
      link: chain.transactionLink(hash),
    };
  });
  expect(result.height).toBe("1733503");
  expect(result.link).toContain("chainId=onyx-1");
  fs.writeFileSync(
    new URL("../../evidence/web/real-transaction-read.json", import.meta.url),
    JSON.stringify(
      { at: new Date().toISOString(), broadcasts: 0, ...result },
      null,
      2,
    ) + "\n",
  );
  console.log(
    "PASS: actual live v2 transaction inclusion verified by browser app module.",
  );
} finally {
  await browser.close();
}
