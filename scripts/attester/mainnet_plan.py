#!/usr/bin/env python3
"""Public mainnet attester plans ONLY. This program cannot sign or broadcast."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import shlex
import sys

import bot
from posting import Sample, posting_plan

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'gnoswap'))
from read import query, status

RPC = 'https://rpc.gno.land:443'
CHAIN = 'gnoland-1'
OWNER = 'g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh'
ORACLE = f'gno.land/r/{OWNER}/imara/oracle/v1'
PATHS = [f'gno.land/p/{OWNER}/imara/mathx/v1', ORACLE, f'gno.land/r/{OWNER}/imara/v2']
KEYS = (
    ('imara-mainnet-attester-1', 'g1nvjgkpzak2kuc732zehp9zs9jczc288q9lprur'),
    ('imara-mainnet-attester-2', 'g1wtew5qxgqzt99qspldctzlk4y8mkmzv9dla677'),
    ('imara-mainnet-attester-3', 'g16zdeexk6qhtc5vp9vuwh5sjyx6nlw8l7ckgal5'),
)
SECRET_NAMES = tuple(f'IMARA_MAINNET_ATTESTER_{i}_MNEMONIC' for i in range(1, 4))
# Rehearsed on a local v1.9.0 node (evidence/local-rehearsal-v1.9.0): posts used
# at most 2,457,121 gas and stored at most 17 bytes.
GAS_WANTED = 3_000_000
GAS_FEE_UGNOT = 3_750  # 1.25 ugnot per 1,000 gas; mainnet charged 1 per 1,000 on 2026-12-16
MAX_DEPOSIT_UGNOT = 10_000

def command(name, price):
    return ['gnokey', 'maketx', 'call', '-pkgpath', ORACLE, '-func', 'Submit',
            '-args', 'GNOT/USD', '-args', str(price), '-gas-wanted', str(GAS_WANTED),
            '-gas-fee', f'{GAS_FEE_UGNOT}ugnot', '-max-deposit', f'{MAX_DEPOSIT_UGNOT}ugnot',
            '-chainid', CHAIN, '-remote', RPC, '-broadcast', name]

def prepare():
    node = status(RPC, CHAIN)
    with ThreadPoolExecutor(max_workers=3) as pool:
        packages = list(pool.map(lambda path: json.loads(query('vm/qpkgmeta_json', path, RPC)[0]), PATHS))
    report = {'chain': CHAIN, 'rpc': RPC, 'oracle': ORACLE, 'quorum': 2,
              'broadcast_enabled': False, 'packages': packages,
              'secret_names': SECRET_NAMES, 'attesters': KEYS}
    if not all(meta.get('path') == path and meta.get('status') == 'live' for meta, path in zip(packages, PATHS)):
        return {**report, 'state': 'not_deployed', 'commands': []}
    # Confirm the deployed oracle uses the approved fixed set before suggesting calls.
    config = query('vm/qfile', ORACLE + '/config.gno', RPC)[0]
    if any(address not in config for _, address in KEYS):
        raise RuntimeError('deployed oracle membership differs from the approved set')
    samples = {}
    for _, address in KEYS:
        text = query('vm/qeval', ORACLE + '.GetAttestation(address("' + address + '"))', RPC)[0]
        match = re.fullmatch(r'\((\d+) int64\)\s*\((\d+) int64\)\s*\((true|false) bool\)', text.strip())
        if not match:
            raise RuntimeError('invalid mainnet oracle sample')
        if match[3] == 'true': samples[address] = Sample(int(match[1]), int(match[2]), 0)
    _, _, price = bot.collect()
    decisions = posting_plan(KEYS, price, int(node['sync_info']['latest_block_height']), samples)
    commands = [shlex.join(command(name, price)) for name, _ in KEYS if decisions[name]['decision'] == 'post']
    digest = hashlib.sha256('\n'.join(commands).encode()).hexdigest()
    return {**report, 'state': 'awaiting_exact_command_review_and_typed_yes',
            'decisions': list(decisions.values()), 'commands': commands, 'price': price,
            'height': int(node['sync_info']['latest_block_height']),
            'gas_fee_ugnot_per_post': GAS_FEE_UGNOT, 'max_deposit_ugnot_per_post': MAX_DEPOSIT_UGNOT,
            'commands_sha256': digest}

if __name__ == '__main__':
    if len(sys.argv) != 1:
        raise SystemExit('Read-only planner: no signing/approval/submit arguments accepted')
    print(json.dumps(prepare(), indent=2))
