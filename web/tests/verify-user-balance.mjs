import { chromium, expect } from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';
const base = process.env.IMARA_WEB_URL ?? 'https://imara-omega.vercel.app';
const output = process.env.IMARA_CHECK_OUTPUT ?? '../evidence/adena-real/vercel';
const address = 'g18m7y7a9kdq08k07pcv9jfa7p8s24jk4ha54yrf';
fs.mkdirSync(output, { recursive: true });
const browser = await chromium.launch({ executablePath: '/usr/bin/chromium' });
const page = await browser.newPage({ viewport: { width: 1440, height: 1120 } });
const observations = [], errors = [], positionReads = [];
let grants = 0, problem = null;
await page.exposeFunction('qaGrant', () => { grants++; });
// Public address only. No private key, signing or substituted chain data.
await page.addInitScript((address) => {
  window.adena = {
    AddEstablish: async () => { await window.qaGrant(); return { code: 0, status: 'success', data: {} }; },
    GetAccount: async () => ({ code: 0, status: 'success', data: { address, chainId: 'onyx-1', coins: '' } }),
    DoContract: async () => { throw Error('Read-only verification cannot sign'); },
  };
}, address);
page.on('pageerror', (error) => errors.push(String(error)));
page.on('response', async (response) => {
  if (!response.url().includes('/api/position')) return;
  positionReads.push({ at: new Date().toISOString(), url: response.url(), status: response.status(), body: await response.text() });
});
const row = (label) => page.locator('.detail-row').filter({ has: page.locator('span', { hasText: label }) });
async function verify() {
  await expect(row('Locked collateral')).toContainText('7 GNOT', { timeout: 60000 });
  await expect(row('Your IMD balance')).toContainText('1.999999 IMD');
  await expect(row('IMD needed to close')).toContainText('3.015 IMD');
  await expect(row('Shortfall to close')).toContainText('1.015001 IMD');
  await expect(page.getByText(/Position and IMD balance: Onyx gnoweb Render/)).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Recent activity', exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Refresh', exact: true })).toBeEnabled({ timeout: 150000 });
  if (process.env.IMARA_REQUIRE_FRESH === '1') {
    await expect(page.locator('.workspace-meta')).toContainText('DemoFeed · price available');
    await expect(page.getByText('Frozen: price unavailable', { exact: true })).toHaveCount(0);
    await expect(page.locator('footer')).toContainText('GNOT $1');
  }
}
async function capture(name) {
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: path.join(output, name), fullPage: true });
  observations.push({ at: new Date().toISOString(), url: page.url(), screenshot: name, text: await page.locator('main').innerText() });
}
try {
  await page.goto(base + '/borrow?instance=demo', { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.locator('.wallet-button').click();
  await expect(page.locator('.wallet-button')).toContainText('g18m7y7');
  await verify();
  await capture('vercel-user-balance-desktop.png');
  const before = grants;
  await page.reload({ waitUntil: 'domcontentloaded' });
  await expect(page.locator('.wallet-button')).toContainText('g18m7y7');
  await verify();
  expect(grants).toBe(before);
  expect(new URL(page.url()).searchParams.get('instance')).toBe('demo');
  await page.setViewportSize({ width: 390, height: 844 });
  await capture('vercel-user-balance-mobile.png');
  expect(positionReads.some((read) => read.status === 200 && read.body.includes("owner's IMD balance (micro-IMD): 1999999"))).toBe(true);
  expect(errors).toEqual([]);
  console.log('PASS: ' + base + ' real position read, balance, shortfall, desktop/mobile, reload and silent restore; zero broadcasts');
} catch (error) {
  problem = String(error);
  await capture('vercel-user-balance-failed.png').catch(() => {});
  throw error;
} finally {
  fs.writeFileSync(path.join(output, 'verification.json'), JSON.stringify({ at: new Date().toISOString(), base, address, problem, errors, grants,
    requireFreshDemo: process.env.IMARA_REQUIRE_FRESH === '1',
    selection: 'Public-address selection only; live Onyx reads, no signing capability', realBroadcasts: 0, positionReads, observations }, null, 2) + '\n');
  await browser.close();
}
