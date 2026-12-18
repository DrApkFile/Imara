export const workflowURL = 'https://api.github.com/repos/DrApkFile/Imara/actions/workflows/attester.yml/dispatches';
export const windows = [
  [Date.parse('2026-12-11T21:47:00Z'), Date.parse('2026-12-26T00:00:00Z')],
];
export const active = (now) => windows.some(([start, end]) => start <= now && now < end);

export async function dispatch(env, { origin, plannedAt, now = Date.now() }, send = fetch, log = console.log) {
  const entry = { event: 'github_dispatch', origin, planned_at: new Date(plannedAt).toISOString(),
    actual_at: new Date(now).toISOString(), workflow: 'DrApkFile/Imara:attester.yml', ref: 'main' };
  if (!active(now) || !active(plannedAt)) {
    log(JSON.stringify({ ...entry, decision: 'paused', status: null }));
    return { paused: true };
  }
  if (!env.GITHUB_TOKEN) {
    log(JSON.stringify({ ...entry, decision: 'missing_secret', status: null }));
    throw Error('GITHUB_TOKEN is not configured');
  }
  let response;
  try {
    response = await send(workflowURL, {
      method: 'POST', headers: {
        Authorization: 'Bearer ' + env.GITHUB_TOKEN,
        Accept: 'application/vnd.github+json', 'Content-Type': 'application/json',
        'User-Agent': 'imara-attester-trigger', 'X-GitHub-Api-Version': '2022-11-28',
      }, body: JSON.stringify({ ref: 'main' }), signal: AbortSignal.timeout(15000),
      redirect: 'manual',
    });
  } catch (error) {
    // A dispatch may have been accepted before a transport timeout. Do not retry it.
    log(JSON.stringify({ ...entry, decision: 'transport_failed', status: null,
      error_kind: error?.name ?? 'Error',
      transport_reason: /redirect/i.test(error?.message ?? '') ? 'redirect_mode' :
        /abort|timeout/i.test(error?.message ?? '') ? 'abort_or_timeout' :
        /header/i.test(error?.message ?? '') ? 'invalid_headers' : 'fetch_failed' }));
    throw Error('GitHub dispatch transport failed; check run history before retrying');
  }
  log(JSON.stringify({ ...entry, decision: response.status === 204 ? 'dispatched' : 'rejected',
    status: response.status, github_request_id: response.headers.get('x-github-request-id') }));
  if (response.status !== 204) throw Error('GitHub dispatch rejected: HTTP ' + response.status);
  return { status: response.status };
}

function authorized(request, expected) {
  const supplied = request.headers.get('Authorization');
  if (!expected || !supplied) return false;
  const candidate = 'Bearer ' + expected;
  let different = supplied.length ^ candidate.length;
  for (let i = 0; i < candidate.length; i++) different |= (supplied.charCodeAt(i) || 0) ^ candidate.charCodeAt(i);
  return different === 0;
}
export default {
  async scheduled(controller, env) {
    await dispatch(env, { origin: 'cloudflare', plannedAt: controller.scheduledTime });
  },
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === 'GET' && url.pathname === '/') return Response.json({
      service: 'imara-attester-trigger', configured: Boolean(env.GITHUB_TOKEN), active: active(Date.now()),
      cutoff_exclusive: new Date(windows[windows.length - 1][1]).toISOString(),
    }, { headers: { 'Cache-Control': 'no-store' } });
    if (url.pathname !== '/trigger' || request.method !== 'POST') return new Response('Not found', { status: 404 });
    if (!authorized(request, env.MANUAL_TRIGGER_TOKEN)) return new Response('Unauthorized', { status: 401 });
    try {
      const result = await dispatch(env, { origin: 'manual', plannedAt: Date.now() });
      return result.paused ? Response.json({ decision: 'paused' }) : new Response(null, { status: 204 });
    } catch {
      return new Response('Dispatch failed; inspect Worker logs and GitHub run history', { status: 502 });
    }
  },
};
