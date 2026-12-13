import { chromium, firefox, webkit, expect } from '@playwright/test';
import fs from 'node:fs';
const base = process.env.IMARA_WEB_URL ?? 'http://127.0.0.1:4173';
const output = process.env.IMARA_CHECK_OUTPUT ?? '../evidence/judging-readiness/browser-local';
fs.mkdirSync(output, {recursive:true});
const results=[];
for (const [name,type] of Object.entries({chromium,firefox,webkit})) {
  let browser, page;
  const errors=[],navigationWarnings=[],record={browser:name,checks:[],errors,navigationWarnings,base,transactions:0};
  let outage=false,reloading=false;
  try {
    const executablePath=name==='chromium'?(process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE??'/usr/bin/chromium'):name==='webkit'?process.env.PLAYWRIGHT_WEBKIT_EXECUTABLE:undefined;
    browser=await type.launch(executablePath?{executablePath}:{});
    page=await browser.newPage({viewport:{width:1440,height:1100}});
    page.on('pageerror',error=>{
      const text=error.stack??String(error);
      // WPE reports cancelled same-origin fetches as page errors during reload,
      // even when their Promise rejection is caught. Keep these visible in the
      // evidence; runtime errors and unhandled rejections still fail the test.
      const line=text.split('\n')[0], prefix='Fetch API cannot load ';
      let cancelledRead=false;
      try {
        const url=new URL(line.slice(prefix.length).replace(/ due to access control checks\.$/,''));
        cancelledRead=line.startsWith(prefix)&&url.origin===new URL(base).origin&&
          /^\/(?:rpc(?:-backup)?\/(?:status|abci_query)|usage\/onyx-(?:live|demo)\.json)$/.test(url.pathname);
      } catch { /* A runtime exception is never classified as a cancelled read. */ }
      if(reloading&&cancelledRead&&line.endsWith('due to access control checks.'))navigationWarnings.push(text);
      else errors.push(String(error));
    });
    page.on('console',message=>{if((message.type()==='error'&&/same key|Each child in a list/.test(message.text()))||message.text().startsWith('IMARA_UNHANDLED_REJECTION'))errors.push(message.text());});
    await page.addInitScript(()=>window.addEventListener('unhandledrejection',event=>console.log('IMARA_UNHANDLED_REJECTION',String(event.reason))));
    await page.route('**/indexer',route=>outage?route.abort('failed'):route.continue());
    await page.goto(base+'/usage?instance=live',{waitUntil:'domcontentloaded',timeout:60000});
    const metrics=page.locator('.usage-metrics');
    await expect(metrics).toContainText('2.51',{timeout:90000});
    await expect(metrics).toContainText('Gross minting');
    await expect(page.locator('.market-strip')).toHaveCount(1);
    await expect(page.getByRole('link',{name:'Design choices and roadmap'})).toHaveAttribute('href','https://github.com/DrApkFile/Imara/blob/main/docs/DESIGN.md');
    await expect(page.getByRole('link',{name:'Usage',exact:true})).toHaveAttribute('aria-current','page');
    await page.screenshot({path:output+'/'+name+'-usage-live-desktop.png',fullPage:true});
    record.checks.push({name:'Live lifetime metrics and footer',text:await metrics.innerText()});
    await page.getByRole('button',{name:'Demo',exact:true}).click();
    await expect(metrics).toContainText('87.425',{timeout:90000});
    await expect(metrics).toContainText('26');
    await expect(page.locator('.market-strip')).toHaveCount(0);
    await expect(page.getByText('Verified block range')).toBeVisible();
    await page.setViewportSize({width:390,height:844});
    await page.screenshot({path:output+'/'+name+'-usage-demo-mobile.png',fullPage:true});
    record.checks.push({name:'Separate Demo totals on mobile',text:await metrics.innerText()});
    outage=true;
    await page.getByRole('button',{name:'Refresh usage',exact:true}).click();
    await expect(page.getByText('Refreshing indexed activity. Showing the last verified totals.')).toBeVisible();
    await expect(metrics).toContainText('87.425');
    reloading=true;
    await page.reload({waitUntil:'domcontentloaded'});
    reloading=false;
    await expect(metrics).toContainText('87.425',{timeout:90000});
    await expect(page).toHaveURL(/\/usage\?instance=demo/);
    await expect(page.locator('.market-strip')).toHaveCount(0);
    record.checks.push({name:'Indexer outage and reload retain verified totals and instance'});
    expect(errors).toEqual([]);
    record.success=true;
  } catch(error) {
    record.success=false;record.failure=String(error);
    await page?.screenshot({path:output+'/'+name+'-failed.png',fullPage:true}).catch(()=>{});
  } finally {results.push(record);await browser?.close();}
}
fs.writeFileSync(output+'/verification.json',JSON.stringify({at:new Date().toISOString(),results},null,2)+'\n');
if(results.some(result=>!result.success))throw Error('Usage browser verification failed; see verification.json');
console.log('PASS: 3 browsers, real chain snapshots/reads, mobile, reload and indexer outage; no transactions.');
