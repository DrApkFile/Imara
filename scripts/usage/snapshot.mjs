#!/usr/bin/env node
// Public chain/indexer reads only. No keys, wallet or broadcast endpoint.
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { emptyUsage, scanUsage, validateUsage } from '../../web/src/usageCore.ts';
const owner = 'g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh';
const endpoint = 'https://indexer.onyx.testnets.gno.land/graphql/query';
const output = new URL('../../web/public/usage/', import.meta.url);
await mkdir(output, { recursive: true });
const requests = new Map();
async function read(query) {
  if (!requests.has(query)) requests.set(query, (async () => {
    for (let attempt = 0; ; attempt++) {
      try {
        const response = await fetch(endpoint, { method: 'POST',
          headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ query }),
          signal: AbortSignal.timeout(20000) });
        if (!response.ok) throw Error('Indexer HTTP ' + response.status);
        const raw = await response.json();
        if (raw.data?.getTransactions === null && raw.errors?.length &&
            raw.errors.every(e => e.message === 'item not found in storage' && JSON.stringify(e.path) === '["getTransactions"]'))
          return { ...raw.data, getTransactions: [] };
        if (raw.errors || !raw.data) throw Error('Indexer failed: ' + JSON.stringify(raw.errors));
        if (query.includes('getTransactions') && !Array.isArray(raw.data.getTransactions)) {
          await writeFile(new URL('../../evidence/judging-readiness/usage-empty-probe.json', import.meta.url), JSON.stringify({query,raw}, null, 2));
        }
        return raw.data;
      } catch (error) {
        if (attempt === 2) throw error;
        await new Promise(resolve => setTimeout(resolve, 1000 * 2 ** attempt));
      }
    }
  })());
  return requests.get(query);
}
await Promise.all(['live', 'demo'].map(async instance => {
  const realm = `gno.land/r/${owner}/imara/${instance === 'live' ? 'v2' : 'demo3'}`;
  // Covers Live publication and all later Demo3 activity. Exact paths isolate totals.
  let seed = emptyUsage('onyx-1', realm, 1733352);
  const path = new URL('onyx-' + instance + '.json', output);
  try { seed = validateUsage(JSON.parse(await readFile(path, 'utf8')), 'onyx-1', realm); }
  catch (error) { if (error.code !== 'ENOENT') throw error; }
  const snapshot = await scanUsage(seed, read, undefined,
    (pages, height) => { if (pages % 20 === 0) console.log(instance, pages, height); });
  await writeFile(path, JSON.stringify(snapshot, null, 2) + '\n');
  console.log(JSON.stringify({ instance, ...snapshot }));
}));
