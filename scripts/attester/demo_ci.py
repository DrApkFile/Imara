#!/usr/bin/env python3
"""Refresh the explicitly labelled Onyx DemoFeed; never calls Clarion or mainnet."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import signal
import shutil
import subprocess
import sys

from bot import CHAIN, RPC, Refused, clean_environment, emit, rpc_read
from run_ci import redact
import schedule

ADDRESS = 'g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh'
REALM = 'gno.land/r/' + ADDRESS + '/imara/demo3'
FEE = 25000
MAX_DEPOSIT = 600000

def command(gnokey, keybase):
    return [gnokey, 'maketx', 'call', '-home', str(keybase), '-insecure-password-stdin',
            '-pkgpath', REALM, '-func', 'SetDemoPrice', '-args', '100000000',
            '-gas-fee', str(FEE) + 'ugnot', '-gas-wanted', '20000000',
            '-max-deposit', str(MAX_DEPOSIT) + 'ugnot', '-chainid', 'onyx-1',
            '-remote', 'https://rpc.onyx.testnets.gno.land:443', '-broadcast', 'imara-dev']

def execute(gnokey, workdir, bundle, run=subprocess.run):
    schedule.require_window()
    if CHAIN != 'onyx-1' or RPC != 'https://rpc.onyx.testnets.gno.land:443':
        raise Refused('Demo runner is restricted to canonical Onyx')
    status = rpc_read('/status', 'Demo chain status')['result']
    if status['node_info']['network'] != 'onyx-1' or status['sync_info']['catching_up']:
        raise Refused('Demo RPC is on the wrong chain or catching up')
    armor, unlock = bundle['armor'], bundle['password']
    if not armor.startswith('-----BEGIN') or not unlock or '\n' in unlock:
        raise Refused('invalid encrypted Demo key bundle')
    workdir.mkdir(mode=0o700, parents=False, exist_ok=False)
    password = secrets.token_urlsafe(48)
    sensitive = [armor, unlock, password]
    try:
        keybase = workdir / 'keybase'
        armor_path = workdir / 'dev.armor'
        fd = os.open(armor_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as output:
            output.write(armor)
        result = run([gnokey, 'import', '-home', str(keybase), '-insecure-password-stdin',
                      '-armor-path', str(armor_path), '-name', 'imara-dev'],
                     input=unlock + '\n' + password + '\n' + password + '\n', text=True,
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30,
                     env=clean_environment())
        if result.returncode:
            raise Refused('Demo key import failed')
        listing = run([gnokey, 'list', '-home', str(keybase)], text=True,
                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=15,
                      env=clean_environment())
        if listing.returncode or f'imara-dev (local) - addr: {ADDRESS} ' not in listing.stdout:
            raise Refused('Demo key does not match the approved deployer')
        schedule.require_window()
        args = command(gnokey, keybase)
        emit('demo_intent', command=args, price_kind='DEMO ONLY, not market data',
             max_cost_ugnot=FEE + MAX_DEPOSIT)
        result = run(args, input=password + '\n', text=True, stdout=subprocess.PIPE,
                     stderr=subprocess.STDOUT, timeout=90, env=clean_environment())
        output = redact(result.stdout, sensitive)
        match = re.search(r'TX HASH:\s*(\S+)', output)
        emit('demo_refresh', output=output, tx_hash=match.group(1) if match else None,
             exit_code=result.returncode)
        if result.returncode or 'OK!' not in output or match is None:
            raise Refused('Demo transaction unconfirmed; reconcile before any retry')
        return 0
    finally:
        shutil.rmtree(workdir)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gnokey', default='gnokey')
    parser.add_argument('--workdir', type=Path, required=True)
    args = parser.parse_args()
    def interrupted(signum, frame):
        raise SystemExit(128 + signum)
    signal.signal(signal.SIGTERM, interrupted)
    raw = os.environ.pop('IMARA_DEMO_KEY_BUNDLE', '')
    try:
        bundle = json.loads(raw)
        return execute(args.gnokey, args.workdir, bundle)
    except Exception as error:
        # Never include restoration output, encrypted armor or unlock values.
        if isinstance(error, subprocess.TimeoutExpired):
            reason = 'timeout; reconcile any transaction before retry'
        else:
            reason = 'Demo refresh failed: ' + type(error).__name__
        print(reason, file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
