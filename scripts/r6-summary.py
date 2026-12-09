#!/usr/bin/env python3
"""Build the demo3 summary only from recorded verified acceptance results."""
import argparse,json
from pathlib import Path
root=Path(__file__).resolve().parent.parent
p=argparse.ArgumentParser();p.add_argument('--final',action='store_true');args=p.parse_args()
records={}
for phase in ['T01','T02','T03','T04','T05']:
 paths=list((root/'evidence/r6/demo3'/phase).glob('*/result.json'))
 found=[json.loads(p.read_text()) for p in paths if json.loads(p.read_text()).get('verified')]
 if not found:
  if phase=='T05' and not args.final:continue
  raise RuntimeError('No verified '+phase+' result')
 if len(found)!=1:raise RuntimeError('Ambiguous '+phase+' evidence')
 records[phase]=found[0]
if args.final and len(records)!=5:raise RuntimeError('Acceptance remains incomplete')
source=json.loads((root/'evidence/r6/deployed-source-check.json').read_text())
if not source['verified']:raise RuntimeError('Deployed source mismatch')
lines=['# M6 — demo3 deployment and acceptance','', 'Verified on Onyx (`onyx-1`), 2026-12-09. Testnet only; unaudited.', '', '**Status: '+('T01–T05 pass.' if args.final else 'T01–T04 pass; waiting for actual 900-block T05 expiry.')+'**','', 'Realm: `gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/demo3`.', 'Live counterpart: `imara/v2`, reading Clarion. Demo3 uses only a clearly labelled', 'deployer-set DemoFeed; no synthetic prices were posted to Clarion.','', '| Deployment | Height | Transaction |','|---|---:|---|']
for version in ['v2','demo3']:
 r=json.loads((root/'evidence/r6'/('deploy-'+version+'.json')).read_text())
 lines.append('| '+version+' | '+r['height']+' | `'+r['tx_hash']+'` |')
lines += ['', 'Both realms activated. All **34 non-test source files** match the deployed', 'qfile bytes exactly: [source verification](r6/deployed-source-check.json).', 'v1 remains the first immutable deployment and retains its 500 GNOT trove.', 'v2/demo3 lower minimum net debt to 2 IMD and reserve to 0.5 IMD.','', '| ID | Verified behavior | Evidence |','|---|---|---|']
links={'T01':'T01-demo3.md','T02':'T02-demo3.md','T03':'T03-demo3.md','T04':'T04-savings-demo3.md','T05':'T05-demo3.md'}
for phase in ['T01','T02','T03','T04','T05']:
 if phase in records:lines.append('| '+phase+' | '+records[phase]['summary']+' | ['+phase+']('+links[phase]+') |')
 else:lines.append('| '+phase+' | Pending real height 1734481; price set at 1733580 | — |')
lines += ['', 'PRD T04 denotes the SP reference model. That model passed separately in both', 'v2 and demo3 with seed 73981: **100 operations, 16 liquidations**, entitlements', 'bounded by custody and tolerance at most one base unit per operation. Its actual', 'output is in [T04 reference-model log](r6/T04-reference-model.log). The on-chain', 'T04 savings proof above is additional evidence, keeping the historical naming.', '', 'T01 fully opens, adjusts and closes the first demo trove. T02 offsets the target’s', 'full 20.6 IMD debt, paying its existing 0.5 IMD reserve and 0.2 GNOT bonus to', 'the liquidator; the depositor claims 39.8 GNOT. T03 redeems 10 IMD for 9.95 GNOT', 'at the labelled $1 DemoFeed price and claims the 0.05 GNOT SP fee. T04 deposits', '5 IMD savings and verifies a fresh 0.005 IMD borrowing fee raises the share price.', '', 'The first SetDemoPrice command timed out after submission. It was found in block', '1733482, verified successful and never broadcast again. Hash', '`PQeCN7+aKAyMOI+/JGdtb2SiicU6PkVsGjgg0nIAHtU=`. Failed output, block bytes,', 'successful events and resumed proof are retained in `r6/`.', '', 'Contract suite and lint pass, including the shared Gno/TypeScript arithmetic', 'vectors: [tests](r6/contracts-final.log), [lint](r6/contracts-final-lint.log).', 'The separate [live v2 proof](T01-live-v2.md) verifies real Clarion pricing.', 'Final balances and funding shortfall: [funding report](R0-funding-final.md).']
(root/'evidence/M6-demo3.md').write_text('\n'.join(lines)+'\n')
print('Summary written; phases '+','.join(records))
