#!/usr/bin/env python3
"""Public plan ONLY for the next version's price feed on Onyx testnet. Cannot sign.

Imara's next version (imara/v3) reads GNOT/USD from Imara's own oracle/v2, not
from Clarion. oracle/v2 was deployed on Onyx with the same three team posters as
the mainnet oracle, so these plans name the mainnet attester keys. A signature
covers the chain id, so a post signed for onyx-1 can never be replayed on mainnet.
"""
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

RPC = 'https://rpc.onyx.testnets.gno.land:443'
CHAIN = 'onyx-1'
OWNER = 'g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh'
ORACLE = f'gno.land/r/{OWNER}/imara/oracle/v2'
PATHS = [f'gno.land/p/{OWNER}/imara/council/v1', ORACLE,
         f'gno.land/r/{OWNER}/imara/imd/v1', f'gno.land/r/{OWNER}/imara/v3']
KEYS = (
    ('imara-mainnet-attester-1', 'g1nvjgkpzak2kuc732zehp9zs9jczc288q9lprur'),
    ('imara-mainnet-attester-2', 'g1wtew5qxgqzt99qspldctzlk4y8mkmzv9dla677'),
    ('imara-mainnet-attester-3', 'g16zdeexk6qhtc5vp9vuwh5sjyx6nlw8l7ckgal5'),
)
SECRET_NAMES = tuple(f'IMARA_MAINNET_ATTESTER_{i}_MNEMONIC' for i in range(1, 4))
# oracle/v2's Submit also moves the published price, so it does more work than
# v1's (2.46M gas on a local v1.9.0 node). Onyx's minimum gas price is 0.001
# ugnot a unit: 20M gas is 20,000 ugnot, plus 25%. gnokey simulates first, so a
# post that would run out of gas is not sent.
GAS_WANTED = 20_000_000
GAS_FEE_UGNOT = 25_000
MAX_DEPOSIT_UGNOT = 100_000

def command(name, price):
    return ['gnokey', 'maketx', 'call', '-pkgpath', ORACLE, '-func', 'Submit',
            '-args', 'GNOT/USD', '-args', str(price), '-gas-wanted', str(GAS_WANTED),
            '-gas-fee', f'{GAS_FEE_UGNOT}ugnot', '-max-deposit', f'{MAX_DEPOSIT_UGNOT}ugnot',
            '-chainid', CHAIN, '-remote', RPC, '-broadcast', name]

def parse_attestation(text):
    match = re.fullmatch(r'\((\d+) int64\)\s*\((\d+) int64\)\s*\((true|false) bool\)', text.strip())
    if not match:
        raise RuntimeError('invalid oracle/v2 sample')
    return Sample(int(match[1]), int(match[2]), 0) if match[3] == 'true' else None

def prepare(fetch_query=query, fetch_status=status, collect=None):
    collect = collect or bot.collect
    node = fetch_status(RPC, CHAIN)
    with ThreadPoolExecutor(max_workers=4) as pool:
        packages = list(pool.map(lambda path: json.loads(fetch_query('vm/qpkgmeta_json', path, RPC)[0]), PATHS))
    report = {'chain': CHAIN, 'rpc': RPC, 'oracle': ORACLE, 'quorum': 2,
              'packages': packages, 'secret_names': SECRET_NAMES, 'attesters': KEYS}
    if not all(meta.get('path') == path and meta.get('status') == 'live' for meta, path in zip(packages, PATHS)):
        return {**report, 'state': 'not_deployed', 'commands': []}
    # Posters can change through the council, so read the live list, not the source.
    posters = fetch_query('vm/qeval', ORACLE + '.Posters()', RPC)[0]
    if any(address not in posters for _, address in KEYS):
        raise RuntimeError('oracle/v2 posters differ from the approved set')
    samples = {}
    for _, address in KEYS:
        sample = parse_attestation(fetch_query('vm/qeval', ORACLE + '.GetAttestation(address("' + address + '"))', RPC)[0])
        if sample:
            samples[address] = sample
    _, _, price = collect()
    height = int(node['sync_info']['latest_block_height'])
    decisions = posting_plan(KEYS, price, height, samples)
    commands = [shlex.join(command(name, price)) for name, _ in KEYS if decisions[name]['decision'] == 'post']
    return {**report, 'state': 'awaiting_exact_command_review_and_typed_yes',
            'decisions': list(decisions.values()), 'commands': commands, 'price': price,
            'height': height, 'gas_fee_ugnot_per_post': GAS_FEE_UGNOT,
            'max_deposit_ugnot_per_post': MAX_DEPOSIT_UGNOT,
            'commands_sha256': hashlib.sha256('\n'.join(commands).encode()).hexdigest()}

if __name__ == '__main__':
    if len(sys.argv) != 1:
        raise SystemExit('Read-only planner: no signing/approval/submit arguments accepted')
    print(json.dumps(prepare(), indent=2))
