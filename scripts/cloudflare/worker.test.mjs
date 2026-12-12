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
