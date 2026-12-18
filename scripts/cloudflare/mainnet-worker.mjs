// Mainnet trigger: dispatches the mainnet attester workflow. No chain client or keys.
export const workflowURL = 'https://api.github.com/repos/DrApkFile/Imara/actions/workflows/mainnet-attester.yml/dispatches';
export const cutoff = Date.parse('2026-12-26T00:00:00Z');
export async function scheduled(controller, env, send = fetch, log = console.log, now = Date.now()) {
  const base = { event: 'mainnet_plan_dispatch', planned_at: new Date(controller.scheduledTime).toISOString(), broadcast_enabled: false };
  if (env.IMARA_MAINNET_ENABLED !== 'true' || now >= cutoff || controller.scheduledTime >= cutoff) {
    log(JSON.stringify({ ...base, decision: 'disabled', status: null })); return;
  }
  if (!env.GITHUB_TOKEN) throw Error('Mainnet trigger PAT is not configured');
  const response = await send(workflowURL, { method: 'POST', redirect: 'manual',
    headers: { Authorization: 'Bearer ' + env.GITHUB_TOKEN, Accept: 'application/vnd.github+json',
      'Content-Type': 'application/json', 'User-Agent': 'imara-mainnet-attester-trigger', 'X-GitHub-Api-Version': '2022-11-28' },
    body: JSON.stringify({ ref: 'main' }), signal: AbortSignal.timeout(15000) });
  log(JSON.stringify({ ...base, status: response.status, decision: response.status === 204 ? 'planned' : 'rejected' }));
  if (response.status !== 204) throw Error('Mainnet plan dispatch rejected: HTTP ' + response.status);
}
// Public readiness check: reports only booleans, never the token.
export function readiness(env, now = Date.now()) {
  return { service: 'imara-mainnet-attester-trigger', broadcast_enabled: false,
    dispatch_enabled: env.IMARA_MAINNET_ENABLED === 'true' && now < cutoff,
    token_configured: Boolean(env.GITHUB_TOKEN), cutoff: new Date(cutoff).toISOString() };
}
// Cloudflare calls scheduled(controller, env, ctx): pass only the first two so ctx never lands in send.
export default {
  async scheduled(controller, env) { await scheduled(controller, env); },
  fetch(request, env) { return Response.json(readiness(env || {})); },
};
