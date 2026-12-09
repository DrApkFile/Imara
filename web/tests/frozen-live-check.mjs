import { chromium, expect } from "@playwright/test";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";
const out = fileURLToPath(new URL("../../evidence/web/", import.meta.url));
const rpc = "https://rpc.onyx.testnets.gno.land:443";
const realm = "gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2";
const log = path.join(out, "natural-frozen-progress.jsonl");
for (let poll = 0; poll < 100; poll++) {
  const url = new URL(rpc + "/abci_query");
  url.searchParams.set("path", JSON.stringify("vm/qeval"));
  url.searchParams.set(
    "data",
    "0x" + Buffer.from(realm + ".OraclePrice()").toString("hex"),
  );
  const raw = await (
    await fetch(url, { signal: AbortSignal.timeout(25000) })
  ).json();
  const base = raw.result.response.ResponseBase;
  if (base.Error) throw Error(JSON.stringify(base.Error));
  const decoded = Buffer.from(base.Data, "base64").toString();
  fs.appendFileSync(
    log,
    JSON.stringify({ at: new Date().toISOString(), decoded }) + "\n",
  );
  if (decoded.includes("(false bool)")) break;
  if (poll === 99)
    throw Error("Actual Clarion freeze was not observed; no proof claimed");
  await new Promise((resolve) => setTimeout(resolve, 40000));
}
const executablePath = process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE;
const browser = await chromium.launch({
  headless: true,
  ...(executablePath ? { executablePath } : {}),
});
const page = await browser.newPage({ viewport: { width: 1440, height: 1120 } });
const errors = [];
page.on("pageerror", (e) => errors.push(String(e)));
await page.addInitScript(() => {
  window.adena = {
    AddEstablish: async () => ({ code: 0, status: "success", data: {} }),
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
      throw Error("Read-only QA");
    },
  };
});
try {
  await page.goto("http://127.0.0.1:5173/borrow", {
    waitUntil: "domcontentloaded",
    timeout: 60000,
  });
  await expect(page.locator(".frozen-banner")).toBeVisible({ timeout: 60000 });
  await page.locator(".wallet-button").click();
  await expect(
    page.getByRole("heading", { name: "Adjust your trove" }),
  ).toBeVisible({ timeout: 60000 });
  for (const action of ["Borrow", "WithdrawColl"]) {
    await page.locator("#adjust-action").selectOption(action);
    await page.locator("#adjust-amount").fill("0.001");
    await expect(
      page.locator("main").getByRole("button", { name: "Confirm adjustment" }),
    ).toBeDisabled();
  }
  for (const action of ["AddColl", "Repay"]) {
    await page.locator("#adjust-action").selectOption(action);
    await page.locator("#adjust-amount").fill("0.001");
    await expect(
      page.locator("main").getByRole("button", { name: "Confirm adjustment" }),
    ).toBeEnabled();
  }
  await page.screenshot({
    path: path.join(out, "frozen-live-borrow.png"),
    fullPage: true,
  });
  await page.locator("#adjust-action").selectOption("CloseTrove");
  await expect(page.locator(".form-hint")).toContainText("more IMD to close");
  const closeReason = await page.locator(".form-hint").innerText();
  await page.getByRole("link", { name: "Earn", exact: true }).click();
  await page.locator("#sp-amount").fill("0.001");
  await expect(
    page.getByRole("button", { name: "Deposit IMD", exact: true }),
  ).toBeEnabled();
  await page.locator("#savings-amount").fill("0.001");
  await expect(
    page.getByRole("button", { name: "Deposit into savings" }),
  ).toBeEnabled();
  await page.screenshot({
    path: path.join(out, "frozen-live-earn.png"),
    fullPage: true,
  });
  await page.getByRole("link", { name: "Redeem", exact: true }).click();
  await page.locator("#redeem-amount").fill("0.005");
  await expect(
    page.getByRole("button", { name: "Redeem IMD", exact: true }),
  ).toBeDisabled();
  await page.screenshot({
    path: path.join(out, "frozen-live-redeem.png"),
    fullPage: true,
  });
  await page.getByRole("link", { name: "System", exact: true }).click();
  await page.screenshot({
    path: path.join(out, "frozen-live-system.png"),
    fullPage: true,
  });
  expect(errors).toEqual([]);
  fs.writeFileSync(
    path.join(out, "natural-frozen-check.json"),
    JSON.stringify(
      {
        at: new Date().toISOString(),
        actualOracleStaleness: true,
        broadcasts: 0,
        riskyActionsDisabled: true,
        addCollRepaySPAndSavingsEnabled: true,
        closeDisabledOnlyForActualFeeShortfall: closeReason,
        errors,
        text: await page.locator("main").innerText(),
      },
      null,
      2,
    ) + "\n",
  );
  console.log(
    "PASS: natural Clarion staleness explains freezing, disables risk increases and preserves funded risk reduction / earn actions.",
  );
} finally {
  await browser.close();
}
