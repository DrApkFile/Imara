#!/usr/bin/env python3
"""Render measured wallet balances and the revised 216-run oracle budget."""
import argparse,json
from pathlib import Path
root=Path(__file__).resolve().parent.parent
p=argparse.ArgumentParser();p.add_argument('snapshot');p.add_argument('--final',action='store_true');a=p.parse_args()
snapshot=root/'evidence/r6'/('balances-'+a.snapshot+'.json')
records=json.loads(snapshot.read_text());accounts=records['accounts']
report=root/'evidence/R0-funding-final.md';history=root/'evidence/r6/funding-before-R6.md'
if not history.exists():history.write_text(report.read_text())
def amount(n):return str(n//1000000)+'.'+str(n%1000000).zfill(6)
phase='Final verified balances after deployment, proofs, transfers and manual price refresh.' if a.final else 'Interim balances: T05 and final redistribution are pending.'
lines=['# R0 final funding — R6','', 'Updated 2026-12-09. '+phase,'', 'The prior 150-GNOT/key report is preserved in [historical funding](r6/funding-before-R6.md).','', 'Continuous window: **2026-12-17 12:00 UTC to 2026-12-22 00:00 UTC**,', 'every 30 minutes, half-open interval; manual otherwise. This is 108 hours and', '**216 submissions per attester**. At 25,000ugnot gas + 600,000ugnot storage', 'allowance, budget **135 GNOT per key, 405 GNOT total**. Manual runs and future', 'funding fees are additional. The user will top up daily before December 17;', 'unreceived future faucet claims have not been counted.','', 'Priority: v2 + demo3 deploys, fresh real-price small live v2 trove, demo3', 'T01–T05, then attesters; retain **at least 20 GNOT in imara-dev**.','', 'Balances were checked before broadcasting: dev 100 GNOT; attesters', '309.155834 / 9.155833 / 9.155833 GNOT. The 300 GNOT top-up was confirmed.', 'The displayed 200 GNOT attester-1 → dev transfer cost 0.025 GNOT and is verified', 'at height 1733319. Both realms are active. Live v2 locked 133.633646 GNOT at', '200% ICR for a 2 IMD borrow. Demo3 retains 90 GNOT after its proofs. v1 and', 'its 500 GNOT collateral remain untouched. Collateral and Clarion stake are', 'excluded from liquid gas balances.','', '| Account | Verified GNOT | Target GNOT | Shortfall GNOT |','|---|---:|---:|---:|']
shortfall=0
for key,value in accounts.items():
 target=20000000 if key=='imara-dev' else 135000000
 deficit=max(0,target-value['balance_ugnot'])
 if key!='imara-dev':shortfall+=deficit
 lines.append('| '+key+' | '+amount(value['balance_ugnot'])+' | '+amount(target)+' | '+amount(deficit)+' |')
lines += ['', '**'+('Exact remaining' if a.final else 'Current, before final redistribution')+' attester shortfall: '+amount(shortfall)+' GNOT.**','This excludes future native funding transfer fees and manual price submissions.', '', 'Snapshot: ['+snapshot.name+'](r6/'+snapshot.name+'), read at '+records['at']+'.', 'The retained 0.625 GNOT/call allowance is conservative. The manual run before', 'live open measured 0.3363 / 0.3363 / 0.5378 GNOT per submission, including actual', 'storage deposits; no future cost decrease or storage refund is assumed.','', 'The bot posts funded keys and verifies fresh quorum before a loud failure below', 'one day of estimated runway (30 GNOT). The first R6 manual run did this correctly', 'for keys 2/3. Exact source timestamps, medians, hashes, fees and storage deposits:', '[manual oracle log](r6/manual-oracle-before-open.log).']
if a.final:
 lines += ['', 'All final funding commands were displayed before broadcasting; each transfer and', 'the hosted manual refresh are preserved in `evidence/r6/`. Funding targets cover', 'the scheduled window only. Keep topping up to cover remaining manual runs as well.']
else:
 lines += ['', '**Final balances and final shortfall: — (pending T05, transfers and final fees).**', 'Funds above the 20 GNOT deployer reserve will be distributed after the proofs.', 'The exact final commands will be displayed before signing.']
report.write_text('\n'.join(lines)+'\n')
print('Report updated from '+snapshot.name+'; shortfall '+amount(shortfall)+' GNOT')
