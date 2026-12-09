#!/usr/bin/env python3
"""Onyx DEMO acceptance proofs. No live realm deployment or live realm writes."""
import argparse
import base64
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
RPC = 'https://rpc.onyx.testnets.gno.land:443'
DEPLOYER = 'g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh'
BOB = 'g1ad2t233d3gqs063zq0l8ktuvz5yu3ccuz7kjdk'
DEMO = 'gno.land/r/' + DEPLOYER + '/imara/demo'
KEYS = {'imara-dev': DEPLOYER, 'imara-attester-1': BOB}


def stamp():
    return datetime.now(timezone.utc).isoformat()


def integers(value):
    return [int(x) for x in re.findall(r'\((-?\d+) (?:u?int64|int)\)', value)]


def check(condition, reason):
    if not condition:
        raise RuntimeError(reason)


class Proof:
    def __init__(self, acceptance, attempt="initial"):
        self.acceptance = acceptance
        check(re.fullmatch(r'[a-zA-Z0-9-]+', attempt) is not None, 'Invalid attempt name')
        self.directory = ROOT / 'evidence/m6/demo' / acceptance / attempt
        self.directory.mkdir(parents=True, exist_ok=True)
        self.txns = []
        self.observations = []
        self.counter = 0

    def save(self, name, value):
        path = self.directory / (name + '.json')
        check(not path.exists(), 'Evidence exists; inspect chain state before choosing another attempt: ' + str(path))
        path.write_text(json.dumps(value, indent=2) + '\n')

    def query(self, expression):
        self.counter += 1
        url = RPC + '/abci_query?' + urlencode({'path': json.dumps('vm/qeval'),
                                               'data': '0x' + (DEMO + '.' + expression).encode().hex()})
        record = {'at': stamp(), 'expression': DEMO + '.' + expression}
        try:
            with urlopen(Request(url, headers={'Cache-Control': 'no-cache'}), timeout=25) as response:
                record['raw'] = json.loads(response.read())
            base = record['raw']['result']['response']['ResponseBase']
            check(base.get('Error') is None, 'ABCI read error: ' + str(base.get('Error')))
            record['decoded'] = base64.b64decode(base['Data']).decode()
        except Exception as error:
            record['error'] = str(error)
            self.save('read-' + str(self.counter), record)
            raise
        self.save('read-' + str(self.counter), record)
        self.observations.append({'expression': expression, 'decoded': record['decoded']})
        return record['decoded']

    def value(self, expression):
        result = integers(self.query(expression))
        check(len(result) == 1, 'Expected exactly one integer: ' + expression)
        return result[0]

    def guard(self):
        check(DEMO.endswith('/imara/demo'), 'Only the DEMO instance is allowed')
        page = self.query('Render(":params")')
        check('DEMO' in page and 'deployer-set price' in page, 'Realm is not labelled DEMO')
        listing = subprocess.run([str(Path.home() / '.gno/bin/gnokey'), 'list'], capture_output=True,
                                 text=True, timeout=20)
        check(listing.returncode == 0, 'Cannot inspect testnet keys')
        for name, address in KEYS.items():
            check(f'{name} (local) - addr: {address} ' in listing.stdout, 'Unexpected key: ' + name)
        with urlopen(RPC + '/status', timeout=25) as response:
            status = json.loads(response.read())['result']
        check(status['node_info']['network'] == 'onyx-1' and not status['sync_info']['catching_up'],
              'Wrong chain or RPC catching up')

    def call(self, label, function, *args, **options):
        # Retry only a proven read failure before gnokey could sign/broadcast.
        for attempt in range(3):
            current = label if attempt == 0 else label + '-account-read-retry-' + str(attempt)
            try:
                return self.call_once(current, function, *args, **options)
            except RuntimeError:
                path = self.directory / (current + '.json')
                if not path.exists():
                    raise
                record = json.loads(path.read_text())
                text = record.get('output', '')
                if record.get('tx_hash') or record.get('unknown_outcome') or 'query account' not in text or 'unable to call RPC method abci_query' not in text or attempt == 2:
                    raise
                print(json.dumps({'retrying_prebroadcast_account_read': current}), flush=True)

    def call_once(self, label, function, *args, key='imara-dev', send=0, expected_error=None):
        check(key in KEYS, 'Unrecognised signer')
        check(not (self.directory / (label + '.json')).exists(), 'Transaction evidence already exists: ' + label)
        command = [str(Path.home() / '.gno/bin/gnokey'), 'maketx', 'call', '-insecure-password-stdin',
                   '-pkgpath', DEMO, '-func', function]
        for arg in args:
            command += ['-args', str(arg)]
        if send:
            command += ['-send', str(send) + 'ugnot']
        if expected_error:
            # Include the rejection in a real block so the failed tx has a verifiable hash.
            command += ['-simulate', 'skip']
        command += ['-gas-fee', '100000ugnot', '-gas-wanted', '20000000', '-max-deposit', '10000000ugnot',
                    '-chainid', 'onyx-1', '-remote', RPC, '-broadcast', key]
        private = Path.home() / '.config/imara-onyx'
        if key != 'imara-dev':
            private /= 'attesters'
        secret = (private / (key + '.passphrase')).read_bytes()
        env = os.environ.copy()
        env['GNOROOT'] = str(Path.home() / '.gno/src')
        record = {'at': stamp(), 'command': shlex.join(command), 'realm': DEMO}
        try:
            result = subprocess.run(command, input=secret, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    timeout=120, env=env)
            record['exit_code'] = result.returncode
            record['output'] = result.stdout.replace(secret.strip(), b'[REDACTED]').decode()
        except subprocess.TimeoutExpired as error:
            record['output'] = (error.stdout or b'').replace(secret.strip(), b'[REDACTED]').decode()
            record['unknown_outcome'] = True
        match = re.search(r'TX HASH:\s*(\S+)', record['output'])
        record['tx_hash'] = match.group(1) if match else None
        height = re.search(r'HEIGHT:\s*(\d+)', record['output'])
        record['height'] = int(height.group(1)) if height else None
        success = record.get('exit_code') == 0 and 'OK!' in record['output'] and match is not None
        record['expected_error'] = expected_error
        record['verified'] = (bool(match) and expected_error in record['output'] and record.get('exit_code', 0) != 0) if expected_error else success
        self.save(label, record)
        print(json.dumps({'step': label, 'function': function, 'tx_hash': record['tx_hash'],
                          'height': record['height'], 'verified': record['verified']}), flush=True)
        check(record['verified'], 'Transaction not verified; reconcile before retrying: ' + label)
        self.txns.append(record)
        return record

    def payout(self, record, who, amount):
        match = re.search(r'^EVENTS:\s*(.*)$', record['output'], re.M)
        check(match is not None, 'No native payout events')
        events = json.loads(match.group(1))
        actual = sum(int(coin['amount']) for event in events if event.get('to') == who
                     for coin in event.get('coins', []) if coin['denom'] == 'ugnot')
        check(actual == amount, f'Native payout {actual}, expected {amount}')

    def finish(self, summary):
        record = {'acceptance': self.acceptance, 'at': stamp(), 'realm': DEMO, 'verified': True,
                  'summary': summary, 'transactions': self.txns, 'observations': self.observations}
        self.save('result', record)
        filename = 'T04-savings-demo.md' if self.acceptance == 'T04' else self.acceptance + '-demo.md'
        lines = ['# ' + self.acceptance + ' DEMO proof', '', summary, '', 'Realm: `' + DEMO + '`.', '',
                 '| Function | Height | Transaction hash |', '|---|---:|---|']
        lines += ['| ' + r['command'].split(' -func ')[1].split(' ')[0] + ' | ' + str(r['height']) +
                  ' | `' + r['tx_hash'] + '` |' for r in self.txns]
        if self.acceptance == 'T05':
            timer = json.loads((ROOT / 'evidence/m6/demo/stale-window.json').read_text())
            lines += ['', 'Price-setting transaction: `' + timer['price_tx_hash'] + '` at height ' + str(timer['set_height']) + '.',
                      'First stale height: ' + str(timer['first_stale_height']) + '.']
        lines += ['', 'Verified readbacks, assertions and raw outputs: `m6/demo/' + self.acceptance + '/`.',
                  'This instance uses a clearly labelled deployer-set DemoFeed. No Clarion prices are changed.']
        path = ROOT / 'evidence' / filename
        check(not path.exists(), 'Acceptance summary already exists')
        path.write_text('\n'.join(lines) + '\n')
        print(json.dumps({'acceptance': self.acceptance, 'verified': True, 'summary': summary}), flush=True)


def t01(proof):
    check(integers(proof.query('Totals()')) == [0, 0, 0], 'T01 requires a fresh DEMO instance')
    proof.call('01-demo-price', 'SetDemoPrice', 100000000)
    proof.call('02-owner-open', 'OpenTrove', 10000000, send=30000000)
    proof.call('03-second-owner-open', 'OpenTrove', 20000000, key='imara-attester-1', send=40000000)
    # Real IMD from the second borrow covers the first owner's actual borrowing fees.
    proof.call('04-cover-close-fee', 'Transfer', DEPLOYER, 100000, key='imara-attester-1')
    proof.call('05-add-collateral', 'AddColl', send=1000000)
    proof.call('06-borrow-more', 'Borrow', 1000000)
    proof.call('07-repay', 'Repay', 1000000)
    proof.call('08-withdraw-collateral', 'WithdrawColl', 1000000)
    check(proof.value('GetTrove("' + DEPLOYER + '").Debt') == 12055000, 'Adjusted debt mismatch')
    result = proof.call('09-close', 'CloseTrove')
    proof.payout(result, DEPLOYER, 30000000)
    check(proof.value('GetTrove("' + DEPLOYER + '").Debt') == 0, 'Owner trove did not close')
    check(proof.value('GetTrove("' + BOB + '").Debt') == 22100000, 'Second owner trove changed')
    check(proof.value('TotalSupply()') == 22100000, 'Supply/debt mismatch after close')
    proof.finish('Open, add collateral, borrow, repay, withdraw and close succeeded. Close returned 30 GNOT; remaining supply equals the second trove debt.')


def t02(proof):
    check(proof.value('GetTrove("' + DEPLOYER + '").Debt') == 0, 'T01 must finish first')
    proof.call('01-open-SP-provider-trove', 'OpenTrove', 50000000, send=100000000)
    proof.call('02-deposit-SP', 'DepositSP', 25000000)
    before_supply = proof.value('TotalSupply()')
    before_balance = proof.value('BalanceOf("' + DEPLOYER + '")')
    proof.call('03-demo-price-drop', 'SetDemoPrice', 50000000)
    result = proof.call('04-liquidate', 'Liquidate', BOB)
    proof.payout(result, DEPLOYER, 200000)
    check(proof.value('BalanceOf("' + DEPLOYER + '")') == before_balance + 2000000,
          'Liquidator did not receive 2 IMD reserve')
    check(proof.value('TotalSupply()') == before_supply - 22100000, 'Full trove debt was not burned')
    check(proof.value('GetTrove("' + BOB + '").Debt') == 0, 'Target trove remains open')
    check(proof.value('SPDepositOf("' + DEPLOYER + '")') == 2900000, 'SP did not offset full debt')
    check(proof.value('SPGainOf("' + DEPLOYER + '")') == 39800000, 'SP collateral gain mismatch')
    claim = proof.call('05-claim-SP-collateral', 'ClaimSPGains')
    proof.payout(claim, DEPLOYER, 39800000)
    proof.finish('25 IMD deposited; SP burned the full 22.1 IMD debt and retained 2.9 IMD. Liquidator received 2 IMD plus 0.2 GNOT. SP depositor claimed 39.8 GNOT.')


def t03(proof):
    proof.call('01-restore-demo-dollar-price', 'SetDemoPrice', 100000000)
    before = proof.value('BalanceOf("' + BOB + '")')
    before_coll = proof.value('GetTrove("' + DEPLOYER + '").Collateral')
    before_debt = proof.value('GetTrove("' + DEPLOYER + '").Debt')
    result = proof.call('02-redeem-ten-IMD', 'Redeem', 10000000, 50, key='imara-attester-1')
    proof.payout(result, BOB, 9950000)
    check(proof.value('BalanceOf("' + BOB + '")') == before - 10000000, 'Redemption burn mismatch')
    check(proof.value('GetTrove("' + DEPLOYER + '").Collateral') == before_coll - 10000000,
          'Redemption gross collateral mismatch')
    check(proof.value('GetTrove("' + DEPLOYER + '").Debt') == before_debt - 10000000,
          'Redemption debt mismatch')
    check(proof.value('SPGainOf("' + DEPLOYER + '")') == 50000, 'Redemption fee gain mismatch')
    claim = proof.call('03-claim-redemption-fee', 'ClaimSPGains')
    proof.payout(claim, DEPLOYER, 50000)
    proof.finish('10 IMD burned at DemoFeed $1/GNOT; redeemer received 9.95 GNOT, worth $9.95 at that price. The 0.05 GNOT fee was credited to and claimed by the SP depositor.')


def t04(proof):
    proof.call('01-savings-deposit', 'DepositSavings', 5000000)
    check(proof.value('SavingsSharesOf("' + DEPLOYER + '")') > 0, 'No savings shares minted')
    assets = proof.value('SavingsAssets()')
    fees = proof.value('SavingsTotalFees()')
    price = proof.value('SavingsSharePrice()')
    proof.call('02-borrow-generates-saver-fee', 'Borrow', 1000000)
    check(proof.value('SavingsAssets()') == assets + 5000, 'Borrow fee did not accrue to savings')
    check(proof.value('SavingsTotalFees()') == fees + 5000, 'Cumulative savings fee mismatch')
    check(proof.value('SavingsSharePrice()') > price, 'Savings share price did not increase')
    proof.query('Render(":savings")')
    proof.finish('5 IMD savings deposit minted sIMD shares. Borrowing 1 IMD accrued 0.005 IMD to savers and increased the share price. The savings page shows the realised-rate history gate.')


def stale_start(proof):
    check(proof.value('GetTrove("' + DEPLOYER + '").Debt') > 0, 'Need an open trove for freeze proof')
    result = proof.call('01-start-real-staleness-window', 'SetDemoPrice', 100000000)
    check(result['height'] is not None, 'Missing actual price-setting height')
    target = result['height'] + 901
    marker = ROOT / 'evidence/m6/demo/stale-window.json'
    check(not marker.exists(), 'Staleness timer already exists')
    marker.write_text(json.dumps({'realm': DEMO, 'set_height': result['height'],
                                 'first_stale_height': target, 'price_tx_hash': result['tx_hash']}, indent=2) + '\n')
    print(json.dumps({'stale_window_started': True, 'first_stale_height': target}), flush=True)


def t05(proof):
    marker = json.loads((ROOT / 'evidence/m6/demo/stale-window.json').read_text())
    check(marker['realm'] == DEMO, 'Wrong stale-price marker')
    with urlopen(RPC + '/status', timeout=25) as response:
        height = int(json.loads(response.read())['result']['sync_info']['latest_block_height'])
    check(height >= marker['first_stale_height'], 'Real 900-block window has not expired')
    price = proof.query('OraclePrice()')
    check('(false bool)' in price and 'stale' in price, 'Demo oracle is not stale')
    debt = proof.value('GetTrove("' + DEPLOYER + '").Debt')
    collateral = proof.value('GetTrove("' + DEPLOYER + '").Collateral')
    supply = proof.value('TotalSupply()')
    proof.call('01-stale-borrow-refused', 'Borrow', 1000000, expected_error='ERR_ORACLE_UNAVAILABLE')
    check(proof.value('GetTrove("' + DEPLOYER + '").Debt') == debt, 'Frozen borrow changed debt')
    check(proof.value('GetTrove("' + DEPLOYER + '").Collateral') == collateral, 'Frozen borrow changed collateral')
    check(proof.value('TotalSupply()') == supply, 'Frozen borrow minted IMD')
    check('Frozen: price unavailable' in proof.query('Render("")'), 'Frozen banner missing')
    proof.call('02-repay-works-while-frozen', 'Repay', 1000000)
    check(proof.value('GetTrove("' + DEPLOYER + '").Debt') == debt - 1000000,
          'Risk-reducing repayment failed while frozen')
    proof.call('03-restore-demo-after-freeze-proof', 'SetDemoPrice', 100000000)
    check('(true bool)' in proof.query('OraclePrice()'), 'Demo price was not restored after proof')
    proof.finish('After the actual 900-block freshness window, a real included Borrow transaction reverted with ERR_ORACLE_UNAVAILABLE and changed no debt, collateral or supply. Repay still worked while frozen.')


STEPS = {'T01': t01, 'T02': t02, 'T03': t03, 'T04': t04, 'stale-start': stale_start, 'T05': t05}


def wait_for_staleness():
    marker = json.loads((ROOT / 'evidence/m6/demo/stale-window.json').read_text())
    check(marker['realm'] == DEMO, 'Wrong stale-price marker')
    for poll in range(160):
        with urlopen(RPC + '/status', timeout=25) as response:
            status = json.loads(response.read())['result']['sync_info']
        height = int(status['latest_block_height'])
        record = {'at': stamp(), 'height': height, 'target': marker['first_stale_height'],
                  'remaining_blocks': max(0, marker['first_stale_height'] - height)}
        with (ROOT / 'evidence/m6/staleness-progress.jsonl').open('a') as output:
            output.write(json.dumps(record) + '\n')
        print(json.dumps(record), flush=True)
        if height >= marker['first_stale_height']:
            return
        time.sleep(40)
    raise RuntimeError('Timed out waiting for real chain staleness; no stale proof claimed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', choices=STEPS)
    parser.add_argument('--wait', action='store_true', help='T05 only: wait for the actual freshness window')
    parser.add_argument('--attempt', default='initial', help='new evidence folder; never overwrites old attempts')
    parser.add_argument('--execute', action='store_true', help='broadcast DEMO-only proof transactions')
    args = parser.parse_args()
    if not args.execute:
        print(json.dumps({'step': args.step, 'realm': DEMO, 'signers': KEYS, 'broadcast': False,
                          'instructions': 'Use --execute only after reviewing predeploy tests and chain state.'}, indent=2))
        return 0
    try:
        if args.wait:
            check(args.step == 'T05', '--wait is only valid for T05')
            wait_for_staleness()
        proof = Proof(args.step, args.attempt)
        proof.guard()
        STEPS[args.step](proof)
        return 0
    except Exception as error:
        print(json.dumps({'proof_failed': args.step, 'error': str(error)}), flush=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
