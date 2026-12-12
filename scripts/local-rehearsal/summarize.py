#!/usr/bin/env python3
"""Turn receipts.jsonl from a local rehearsal into a Markdown table and budget JSON.
Usage: summarize.py <evidence-dir>"""
import json, sys
from pathlib import Path

d = Path(sys.argv[1])
rows = [json.loads(l) for l in (d/'receipts.jsonl').read_text().splitlines() if l.strip()]
G = lambda u: '—' if u is None else f'{u/1e6:.6f}'
N = lambda n: '—' if n is None else f'{n:,}'
out = ['| Step | Signer | OK | Gas used / wanted | Storage bytes | Storage charge, GNOT | Fee offered, GNOT | Who paid storage |',
       '|---|---|---|---:|---:|---:|---:|---|']
for r in rows:
    payer = r['signer']
    if r['msg'] == 'enablepkg':
        payer = 'creator rh-dev (deducted at enable)'
    out.append(f"| {r['label']} | {r['signer']} | {'yes' if r['ok'] else 'no (refused in simulation, no fee)'} | "
               f"{N(r['gas_used'])} / {N(r['gas_wanted'])} | {N(r['storage_delta_bytes'])} | "
               f"{G(r['storage_fee_ugnot']) if (r['storage_delta_bytes'] or 0) > 0 else ('refund ' + f'{-r['storage_delta_bytes']*100/1e6:.6f}' if (r['storage_delta_bytes'] or 0) < 0 else '0')} | "
               f"{G(r['gas_fee_offered_ugnot'])} | {payer if r['ok'] and (r['storage_delta_bytes'] or 0) > 0 else '—'} |")
(d/'TABLE.md').write_text('\n'.join(out) + '\n')

ok = {r['label']: r for r in rows if r['ok']}
deploy = [('mathx', '01-addpkg-mathx', '02-enable-mathx'), ('oracle', '03-addpkg-oracle', '04-enable-oracle'),
          ('protocol', '06-addpkg-protocol-staged', '07-enable-protocol')]
budget = {'basis': 'local gno v1.8.1 node, mainnet vm/auth params, inert submission + local approver', 'packages': {}}
total_fee = total_storage = 0
for name, sub, en in deploy:
    s, e = ok[sub], ok[en]
    budget['packages'][name] = {'submit_gas_used': s['gas_used'], 'submit_fee_ugnot': s['gas_fee_offered_ugnot'],
        'activation_gas_used_paid_by_approver': e['gas_used'], 'activation_storage_bytes': e['storage_delta_bytes'],
        'activation_storage_ugnot_paid_by_creator': -e['watched_balance_change_ugnot']['rh-dev']}
    total_fee += s['gas_fee_offered_ugnot']; total_storage += -e['watched_balance_change_ugnot']['rh-dev']
budget['deploy_fees_ugnot'] = total_fee
budget['deploy_storage_ugnot'] = total_storage
budget['deploy_total_ugnot'] = total_fee + total_storage
budget['deploy_total_with_30pct_buffer_ugnot'] = round((total_fee + total_storage) * 1.3)
(d/'budget.json').write_text(json.dumps(budget, indent=1) + '\n')
print('\n'.join(out)); print(json.dumps(budget, indent=1))
