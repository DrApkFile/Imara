#!/usr/bin/env python3
"""Sign the mainnet Imara oracle posts that are due, once, then remove the keys.

Runs only from the `sign` job of .github/workflows/mainnet-attester.yml, which is
off unless both repository variables IMARA_MAINNET_ATTESTERS_ENABLED and
IMARA_MAINNET_SIGNING are 'true'. IMARA_MAINNET_SIGNING is set only after the
owner's typed yes to automatic mainnet posts (briefing/MAINNET_AUTOMATION.md).

Each post is `Submit` on the Imara oracle and nothing else, with the planner's
caps (3,000,000 gas, 3,750 ugnot fee, 10,000 ugnot storage cap). gnokey
simulates every post before broadcasting it, so a post the chain would refuse
is not sent and costs nothing. A signer posts at most once per run, only when
the planner says its sample is due (450 blocks old or the market moved 0.5%),
never on retry, and never after the mainnet window in schedule.py (2027-01-03 00:00 UTC).
"""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import shutil
import signal
import subprocess
import sys

import mainnet_plan
import schedule
from run_ci import redact

COST_UGNOT = mainnet_plan.GAS_FEE_UGNOT + mainnet_plan.MAX_DEPOSIT_UGNOT
READY = 'awaiting_exact_command_review_and_typed_yes'
SECRET_PREFIXES = ('IMARA_ATTESTER_', 'IMARA_DEMO_', 'IMARA_MAINNET_')

class Refused(RuntimeError):
    pass

def emit(event, **data):
    print(json.dumps({'event': event, **data}, sort_keys=True), flush=True)

def clean_environment():
    return {k: v for k, v in os.environ.items() if not k.startswith(SECRET_PREFIXES)}

def read_balance(address, target=mainnet_plan):
    text, _ = target.query('bank/balances/' + address, '', target.RPC)
    coins = json.loads(text)
    if not isinstance(coins, str):
        raise Refused(address + ': invalid bank response')
    amounts = {}
    for coin in filter(None, coins.split(',')):
        match = re.fullmatch(r'([0-9]+)([a-zA-Z][a-zA-Z0-9/_-]*)', coin)
        if not match or match[2] in amounts:
            raise Refused(address + ': invalid bank coin string')
        amounts[match[2]] = int(match[1])
    return amounts.get('ugnot', 0)

def signing_command(gnokey, keybase, name, price, target=mainnet_plan):
    public = target.command(name, price)
    if public[:3] != ['gnokey', 'maketx', 'call'] or '-simulate' in public:
        raise Refused('unexpected planner command')
    return [gnokey, 'maketx', 'call', '-home', str(keybase), '-insecure-password-stdin', *public[3:]]

def restore(gnokey, keybase, name, address, mnemonic, password, run):
    result = run([gnokey, 'add', '-home', str(keybase), '-recover', '-nobackup',
                  '-insecure-password-stdin', name],
                 input=mnemonic + '\n' + password + '\n' + password + '\n',
                 text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                 timeout=30, env=clean_environment())
    if result.returncode or f'{name} (local) - addr: {address} ' not in result.stdout:
        raise Refused(name + ': restoration failed or mnemonic gives a different address')

def execute(gnokey, workdir, mnemonics, run=subprocess.run, prepare=None, balance=None,
            target=mainnet_plan, window=None):
    """The workdir must be new; only keys for due posts are restored into it.

    target is the planner module (mainnet_plan, or onyx_v2_plan for the next
    version's oracle on Onyx); window is the schedule check for that target."""
    prepare = prepare or target.prepare
    balance = balance or (lambda address: read_balance(address, target))
    window = window or schedule.require_mainnet_window
    cost = target.GAS_FEE_UGNOT + target.MAX_DEPOSIT_UGNOT
    window()
    if len(mnemonics) != len(target.KEYS) or any(len(m.split()) != 24 for m in mnemonics):
        raise ValueError('all three 24-word attester mnemonic secrets are required')
    plan = prepare()
    if plan.get('state') != READY:
        emit('nothing_to_sign', state=plan.get('state'), chain=plan.get('chain'))
        return 0
    if plan.get('chain') != target.CHAIN or plan.get('oracle') != target.ORACLE:
        raise Refused('planner is not pointed at the expected Imara oracle')
    price = plan['price']
    due = [d for d in plan['decisions'] if d['decision'] == 'post']
    emit('plan', price_8_decimals=price, height=plan['height'], commands=plan['commands'],
         commands_sha256=plan['commands_sha256'],
         decisions=[{k: d[k] for k in ('key', 'decision', 'reason', 'age_blocks', 'move_bps')}
                    for d in plan['decisions']])
    if not due:
        return 0
    secret_by_name = {name: mnemonic for (name, _), mnemonic in zip(target.KEYS, mnemonics)}
    approved = {name: address for name, address in target.KEYS}
    passwords = []
    failures = 0
    workdir.mkdir(mode=0o700, parents=False, exist_ok=False)
    try:
        keybase = workdir / 'keybase'
        for decision in due:
            name, address = decision['key'], decision['address']
            if approved.get(name) != address:
                raise Refused(name + ': not one of the approved attesters')
            if shlex.join(target.command(name, price)) not in plan['commands']:
                raise Refused(name + ': post differs from the printed plan')
            window()
            funds = balance(address)
            if funds < cost:
                emit('post_skipped', key=name, reason='balance below fee plus storage cap',
                     balance_ugnot=funds, needed_ugnot=cost)
                failures += 1
                continue
            password = secrets.token_urlsafe(48)
            passwords.append(password)
            restore(gnokey, keybase, name, address, secret_by_name[name], password, run)
            command = signing_command(gnokey, keybase, name, price, target)
            emit('post_intent', key=name, chain=target.CHAIN, oracle=target.ORACLE,
                 price_8_decimals=price, balance_ugnot=funds,
                 gas_wanted=target.GAS_WANTED, gas_fee_ugnot=target.GAS_FEE_UGNOT,
                 max_deposit_ugnot=target.MAX_DEPOSIT_UGNOT)
            try:
                result = run(command, input=password + '\n', text=True, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, timeout=90, env=clean_environment())
                output, code = result.stdout, result.returncode
            except subprocess.TimeoutExpired:
                output, code = 'timed out; the next run reads the chain before posting again', None
            output = redact(output, [*mnemonics, *passwords])
            tx_hash = re.search(r'TX HASH:\s*(\S+)', output)
            gas_used = re.search(r'GAS USED:\s*(\d+)', output)
            ok = code == 0 and 'OK!' in output and tx_hash is not None
            emit('post', key=name, ok=ok, exit_code=code, tx_hash=tx_hash and tx_hash[1],
                 gas_used=gas_used and int(gas_used[1]), output=output.strip()[-2000:])
            # Never retried here: an unknown outcome is settled by the next run's chain read.
            failures += not ok
        return 1 if failures else 0
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gnokey', default='gnokey')
    parser.add_argument('--workdir', type=Path, required=True)
    args = parser.parse_args()
    mnemonics = [os.environ.pop(name, '').strip() for name in mainnet_plan.SECRET_NAMES]
    def interrupted(signum, frame):
        raise SystemExit(128 + signum)
    signal.signal(signal.SIGTERM, interrupted)
    try:
        return execute(args.gnokey, args.workdir, mnemonics)
    except Exception as error:
        print(redact('Mainnet attester run failed: ' + str(error), mnemonics), file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
