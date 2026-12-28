import test from 'node:test';
import assert from 'node:assert/strict';
import worker, { active, dispatch, workflowURL, windows } from './worker.mjs';
const now = Date.parse('2026-12-12T11:07:00Z');
const env = { GITHUB_TOKEN: 'invalid-fixture-token' };
const metadata = { origin: 'cloudflare', plannedAt: now, now };
test('only the approved UTC windows are active, with exclusive cutoffs', () => {
  for (const [start, end] of windows) {
    assert.equal(active(start - 1), false); assert.equal(active(start), true);
    assert.equal(active(end - 1), true); assert.equal(active(end), false);
  }
});
test('dispatch pins repository, workflow, branch and required headers; logs 204 without secrets', async () => {
  const logs = [], calls = [];
  await dispatch(env, metadata, async (url, init) => {
    calls.push(url); assert.equal(init.method, 'POST'); assert.equal(init.redirect, 'manual'); assert.equal(init.headers.Authorization, 'Bearer ' + env.GITHUB_TOKEN);
    assert.equal(init.headers.Accept, 'application/vnd.github+json');
    assert.equal(init.headers['User-Agent'], 'imara-attester-trigger');
    assert.deepEqual(JSON.parse(init.body), { ref: 'main' });
    return new Response(null, { status: 204, headers: { 'x-github-request-id': 'fixture' } });
  }, (value) => logs.push(value));
  assert.deepEqual(calls, [workflowURL]); assert.equal(JSON.parse(logs[0]).status, 204);
  assert.equal(JSON.parse(logs[0]).origin, 'cloudflare'); assert.ok(!logs.join('').includes(env.GITHUB_TOKEN));
});
test('a delayed event after cutoff does not call GitHub', async () => {
  let calls = 0;
  await dispatch(env, { ...metadata, now: windows[0][1] }, async () => { calls++; }, () => {});
  assert.equal(calls, 0);
});
test('missing secret cannot dispatch and is reported without credentials', async () => {
  let calls = 0; const logs = [];
  await assert.rejects(dispatch({}, metadata, async () => { calls++; }, (value) => logs.push(value)), /not configured/);
  assert.equal(calls, 0); assert.equal(JSON.parse(logs[0]).decision, 'missing_secret');
});
test('GitHub rejection logs status only and is never retried', async () => {
  let calls = 0; const logs = [];
  await assert.rejects(dispatch(env, metadata, async () => { calls++; return new Response(env.GITHUB_TOKEN, { status: 403 }); }, (value) => logs.push(value)), /HTTP 403/);
  assert.equal(calls, 1); assert.equal(JSON.parse(logs[0]).status, 403); assert.ok(!logs.join('').includes(env.GITHUB_TOKEN));
});
test('transport timeout is never retried and never prints the error or token', async () => {
  let calls = 0; const logs = [];
  await assert.rejects(dispatch(env, metadata, async () => { calls++; throw Error(env.GITHUB_TOKEN); }, (value) => logs.push(value)), /check run history/);
  assert.equal(calls, 1); assert.ok(!logs.join('').includes(env.GITHUB_TOKEN));
});
test('public requests cannot invoke the manual trigger', async () => {
  for (const request of [new Request('https://fixture/trigger'), new Request('https://fixture/trigger', { method: 'POST' }), new Request('https://fixture/trigger', { method: 'POST', headers: { Authorization: 'Bearer wrong' } })]) {
    const response = await worker.fetch(request, { MANUAL_TRIGGER_TOKEN: 'invalid-fixture' });
    assert.ok([401, 404].includes(response.status));
  }
});


test('Onyx has no December 16–19 gap and stops exactly January 31', () => {
  for (const time of ['2026-12-16T14:00:00Z', '2026-12-17T10:00:00Z', '2026-12-19T12:00:00Z', '2026-12-21T23:59:59Z', '2026-12-28T12:00:00Z', '2027-01-30T23:59:59Z']) assert.equal(active(Date.parse(time)), true);
  assert.equal(active(Date.parse('2027-01-31T00:00:00Z')), false);
});

import mainnetWorker, { scheduled as mainnetScheduled, workflowURL as mainnetURL, readiness as mainnetReadiness } from './mainnet-worker.mjs';
test('mainnet trigger is disabled by default and cannot call GitHub or a chain', async () => {
  let calls = 0;
  await mainnetScheduled({scheduledTime: now}, { GITHUB_TOKEN: env.GITHUB_TOKEN }, async () => { calls++; }, () => {}, now);
  assert.equal(calls, 0);
});
test('enabled mainnet trigger dispatches only the separate public planning workflow', async () => {
  let calls = 0;
  await mainnetScheduled({scheduledTime: now}, {IMARA_MAINNET_ENABLED:'true', GITHUB_TOKEN:env.GITHUB_TOKEN}, async (url, init) => {
    calls++; assert.equal(url,mainnetURL); assert.ok(url.endsWith('/mainnet-attester.yml/dispatches'));
    assert.deepEqual(JSON.parse(init.body), {ref:'main'});
    return new Response(null,{status:204});
  }, () => {}, now);
  assert.equal(calls,1);
});
test('mainnet trigger refuses the judging cutoff even if enabled', async () => {
  let calls = 0;
  const end=Date.parse('2027-01-03T00:00:00Z');
  await mainnetScheduled({scheduledTime:end}, {IMARA_MAINNET_ENABLED:'true'}, async()=>{calls++;},()=>{},end);
  assert.equal(calls,0);
});

test('public readiness reports the deployed cutoff without exposing any secret', async () => {
  const response=await worker.fetch(new Request('https://fixture/'),env);
  const text=await response.text();
  assert.equal(JSON.parse(text).cutoff_exclusive,'2027-01-31T00:00:00.000Z');
  assert.ok(!text.includes(env.GITHUB_TOKEN));
});

test('mainnet readiness shows only booleans and never the token', () => {
  const before = Date.parse('2026-12-17T00:00:00Z');
  const r = mainnetReadiness({IMARA_MAINNET_ENABLED:'true', GITHUB_TOKEN:'secret-value'}, before);
  assert.equal(r.dispatch_enabled, true); assert.equal(r.token_configured, true);
  assert.ok(!JSON.stringify(r).includes('secret-value'));
  const off = mainnetReadiness({}, before);
  assert.equal(off.dispatch_enabled, false); assert.equal(off.token_configured, false);
  assert.equal(mainnetReadiness({IMARA_MAINNET_ENABLED:'true'}, Date.parse('2026-12-30T00:00:00Z')).dispatch_enabled, true);
  assert.equal(mainnetReadiness({IMARA_MAINNET_ENABLED:'true'}, Date.parse('2027-01-03T00:00:00Z')).dispatch_enabled, false);
});

test('mainnet default export ignores the Cloudflare ctx argument and dispatches with fetch', async () => {
  const realFetch = globalThis.fetch; let calls = 0;
  globalThis.fetch = async (url, init) => { calls++; assert.equal(url, mainnetURL); assert.equal(init.method, 'POST'); return new Response(null, { status: 204 }); };
  const realLog = console.log; console.log = () => {};
  try {
    const ctx = { waitUntil() {}, passThroughOnException() {} };
    await mainnetWorker.scheduled({ scheduledTime: Date.parse('2026-12-17T00:07:00Z') }, { IMARA_MAINNET_ENABLED: 'true', GITHUB_TOKEN: 'x' }, ctx);
  } finally { globalThis.fetch = realFetch; console.log = realLog; }
  assert.equal(calls, 1);
});
