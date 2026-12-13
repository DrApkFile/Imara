#!/usr/bin/env python3
"""One reviewed local Onyx attester top-up. Dry plan by default; no broadcast retries."""
import argparse
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import shlex
import subprocess

import bot
import cutoff_budget
import demo_local as demo
from demo_tx import prepare_document

FEE = 25000

def command(args, address):
    return [args.gnokey, 'maketx', 'send', '-home', str(args.keybase),
            '-insecure-password-stdin', '-to', address, '-send', str(args.amount_ugnot)+'ugnot',
            '-gas-fee', '25000ugnot', '-gas-wanted', '20000000', '-chainid', 'onyx-1',
            '-remote', demo.selected_rpc(), '-simulate', 'skip', '-broadcast', 'imara-dev']

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('attester', type=int, choices=[1, 2, 3])
    p.add_argument('--amount-ugnot', type=int, required=True)
    p.add_argument('--submit', action='store_true')
    p.add_argument('--gnokey', default=str(Path.home()/'.gno/bin/gnokey'))
    p.add_argument('--keybase', type=Path, default=Path.home()/'.config/gno')
    p.add_argument('--state-dir', type=Path, default=Path.home()/'.local/state/imara/feed-topups')
    args = p.parse_args(); name, address = bot.KEYS[args.attester-1]
    if not 0 < args.amount_ugnot <= 300_000_000: raise RuntimeError('top-up outside approved testnet range')
    plan = command(args, address)
    record = {'at': datetime.now(timezone.utc).isoformat(), 'network': 'onyx-1', 'recipient': address,
              'amount_ugnot': args.amount_ugnot, 'gas_fee_ugnot': FEE, 'gas_wanted': 20000000,
              'max_storage_deposit_ugnot': 0, 'command': shlex.join(plan)}
    print(json.dumps(record, indent=2), flush=True)
    if not args.submit: return
    if os.environ.get('GITHUB_ACTIONS') == 'true': raise RuntimeError('imara-dev is local only')
    args.state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    profile = json.loads(cutoff_budget.PROFILE.read_text())
    operation = args.state_dir/(str(profile['through_height'])+'-'+name)
    pending = operation.with_suffix('.pending.json'); confirmed = operation.with_suffix('.confirmed.json')
    with (demo.STATE/'refresh.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
        if list(args.state_dir.glob('*.pending.json')) or confirmed.exists() or (demo.STATE/'pending.json').exists():
            raise RuntimeError('existing signing intent/receipt; reconcile before any new signing')
        demo.chain_status(record)
        funding = cutoff_budget.probe()
        if funding.get('state') == 'UNVERIFIABLE' or funding.get('cost_data_stale'):
            raise RuntimeError('funding forecast is unverifiable/stale')
        recipient = next(row for row in funding['accounts'] if row['address'] == address)
        own = next(row for row in funding['accounts'] if row['address'] == demo.ADDRESS)
        if not recipient['shortfall_ugnot'] or not recipient['shortfall_ugnot'] <= args.amount_ugnot < recipient['shortfall_ugnot']+2_000_000:
            raise RuntimeError('reviewed amount no longer matches the measured shortfall; print a fresh plan')
        reserve = own['target_with_20_percent_buffer_ugnot']+20_000_000
        if own['balance_ugnot']-args.amount_ugnot-FEE < reserve:
            raise RuntimeError('insufficient liquid test funds after reserving Demo through cutoff plus 20 GNOT')
        password_file = Path.home()/'.config/imara-onyx/imara-dev.passphrase'
        if password_file.is_symlink() or password_file.stat().st_mode&0o077: raise RuntimeError('private passphrase permissions unsafe')
        password = password_file.read_text().strip()
        expected = {'@type': '/bank.MsgSend', 'from_address': demo.ADDRESS,
                    'to_address': address, 'amount': str(args.amount_ugnot)+'ugnot'}
        broadcast = prepare_document(args, record, password, plan, expected)
        demo.write_json(pending, record)
        print('Known signed transaction hash:', record['tx_hash'], flush=True)
        result = subprocess.run(broadcast, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                timeout=90, env=demo.clean_environment())
        output = result.stdout.replace(password, '[REDACTED]');record.update(exit_code=result.returncode, output=output)
        demo.write_json(pending, record)
        (Path('evidence/feed-recovery-20261213')/('topup-'+str(args.attester)+'.json')).write_text(json.dumps(record, indent=2)+'\n')
        print(output, flush=True)
        returned = re.search(r'TX HASH:\s*(\S+)', output)
        height = re.search(r'HEIGHT:\s*(\d+)', output)
        if result.returncode or not returned or returned[1] != record['tx_hash'] or not height or 'OK!' not in output:
            raise RuntimeError('uncertain transfer; known hash retained; never automatically retry')
        record['height'] = int(height[1]);demo.write_json(pending, record);pending.rename(confirmed)
        (Path('evidence/feed-recovery-20261213')/('topup-'+str(args.attester)+'.json')).write_text(json.dumps(record, indent=2)+'\n')

if __name__ == '__main__': main()
