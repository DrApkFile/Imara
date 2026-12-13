#!/usr/bin/env python3
"""Local-only $1 Demo3 refresh. No mnemonic, CI key export, Clarion or mainnet."""
import argparse
import base64
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from bot import Refused, clean_environment, fetch_json
import demo_schedule as schedule

RPC = 'https://rpc.onyx.testnets.gno.land:443'
ADDRESS = 'g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh'
REALM = 'gno.land/r/' + ADDRESS + '/imara/demo3'
FEE, DEPOSIT = 25000, 10000
STATE = Path.home() / '.local/state/imara/demo-feed'
INDEXER = 'https://indexer.onyx.testnets.gno.land/graphql/query'
WEB = 'https://onyx.testnets.gno.land/' + REALM.replace('gno.land/', '')

class ReadUnavailable(Refused):
    """No signing happened; the read may be retried."""

def retry_read(operation, label):
    for attempt in range(3):
        try:
            return operation()
        except (OSError, json.JSONDecodeError) as error:
            print(json.dumps({'event': 'demo_read_failed', 'request': label,
                              'attempt': attempt + 1, 'reason': str(error)}),
                  file=sys.stderr, flush=True)
            if attempt == 2:
                raise ReadUnavailable(f'{label}: read failed after 3 attempts: {error}') from None
            time.sleep(2 ** (attempt + 1))

def rpc_read(path, label):
    def fetch():
        raw = fetch_json(RPC + path)
        if not isinstance(raw, dict) or raw.get('error') or not isinstance(raw.get('result'), dict):
            reason = raw.get('error') if isinstance(raw, dict) else 'invalid response body'
            raise OSError('Onyx RPC ' + label + ': ' + str(reason or 'missing result'))
        return raw
    return retry_read(fetch, label)

def indexed_status(now=None):
    def read(query_text):
        request = Request(INDEXER, data=json.dumps({'query': query_text}).encode(),
                          headers={'Content-Type': 'application/json'})
        def fetch():
            with urlopen(request, timeout=15) as response:
                return json.load(response)['data']
        return retry_read(fetch, 'official Onyx indexer ' + query_text)
    height = read('{latestBlockHeight}')['latestBlockHeight']
    if not isinstance(height, int) or height < 1:
        raise Refused('invalid official Onyx indexer height')
    blocks = read('{getBlocks(where:{height:{eq:' + str(height)
                  + '}},limit:1){height chain_id time}}')['getBlocks']
    if not blocks or blocks[0]['height'] != height or blocks[0]['chain_id'] != 'onyx-1':
        raise Refused('official indexer did not verify the Onyx chain')
    age = ((datetime.now(timezone.utc) if now is None else now)
           - datetime.fromisoformat(blocks[0]['time'].replace('Z', '+00:00'))).total_seconds()
    if not -30 <= age <= 120:
        raise Refused('official Onyx indexer block is stale or future-dated')
    return {'node_info': {'network': 'onyx-1'}, 'sync_info': {
        'catching_up': False, 'latest_block_height': str(height)}, 'indexed_block': blocks[0]}

def query(path, data=''):
    raw = rpc_read('/abci_query?' + urlencode({'path': json.dumps(path),
                   'data': '0x' + data.encode().hex()}), path + ' ' + data)
    response = raw['result']['response']
    base = response.get('ResponseBase', response)
    if base.get('Error') or not base.get('Data'):
        raise Refused('Demo read failed: ' + path + ' ' + data + ': '
                      + str(base.get('Error') or 'missing query data'))
    return base64.b64decode(base['Data'], validate=True).decode()

def price():
    request = Request(WEB, headers={'Accept': 'text/markdown', 'Cache-Control': 'no-cache'})
    def fetch():
        with urlopen(request, timeout=15) as response:
            return response.read(100001)
    raw = retry_read(fetch, 'Demo render readback')
    text = raw.decode()
    if len(raw) > 100000 or not text.startswith('# Imara') or '**DEMO' not in text:
        raise Refused('invalid official Onyx Demo render')
    match = re.search(r'set at height (\d+)', text)
    amount = re.search(r'Price \(USD/GNOT, 8 decimals\): (\d+)', text)
    return {'available': bool(match and amount and 'Frozen: price unavailable' not in text),
            'dollar': bool(amount and amount[1] == '100000000'),
            'height': int(match[1]) if match else None, 'source': WEB, 'raw': text}

def chain_status(record):
    for attempt in range(3):
        try:
            status = rpc_read('/status', 'local Demo chain status')['result']
            record['status_source'] = RPC
        except ReadUnavailable as error:
            record['rpc_status_error'] = str(error)
            status = indexed_status()
            record['status_source'] = INDEXER
            record['indexed_block'] = status['indexed_block']
            print('RPC status unavailable; verified current onyx-1 header through the official Onyx indexer.', flush=True)
        if status['node_info']['network'] != 'onyx-1':
            raise Refused('Demo RPC is on the wrong chain; expected onyx-1')
        syncing = status['sync_info']['catching_up']
        if syncing is False or syncing == 'false':
            height = int(status['sync_info']['latest_block_height'])
            if height <= 0:
                raise Refused('invalid Onyx block height')
            return status
        if syncing is not True and syncing != 'true':
            raise Refused('invalid Onyx catching_up flag')
        print(f'Demo preflight: Onyx is catching up; read {attempt + 1}/3.', flush=True)
        if attempt < 2:
            time.sleep(2 ** (attempt + 1))
    raise Refused('Onyx RPC is still catching up after 3 status reads')

def confirmed_price(height):
    for attempt in range(3):
        observed = price()
        if (observed['available'] and observed['dollar'] and observed['height'] is not None
                and observed['height'] >= height):
            return observed
        if attempt < 2:
            print('Demo readback is behind the confirmed transaction; retrying read only.', flush=True)
            time.sleep(2 ** (attempt + 1))
    raise Refused('transaction confirmed but fresh $1 readback not verified; pending intent retained')

def account_read_failed_before_broadcast(output):
    # gnokey wraps QueryHandler errors at this stack frame BEFORE signing.
    # A broadcast trace, positive height or receipt makes the outcome uncertain.
    return (bool(re.search(r' - query account(?:\s|$)', output))
            and not re.search(r'broadcasting bytes|broadcast_tx_|TX HASH:\s*\S+|HEIGHT:\s*[1-9]', output))

def write_json(path, value):
    temporary = path.with_suffix('.tmp')
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as output:
        json.dump(value, output, indent=2)
        output.write('\n')
        output.flush()
        os.fsync(output.fileno())
    temporary.replace(path)

def reconcile(pending, record):
    intent = json.loads(pending.read_text())
    observed = price()
    record['reconciliation'] = observed
    # A stale price may still prove the previous write landed. Read its stored
    # height directly rather than treating expiry as an uncertain transaction.
    at = observed['height']
    dollar = observed['dollar']
    if at is None:
        text = query('vm/qeval', REALM + '.demoHeight')
        match = re.fullmatch(r'\((\d+) int64\)\s*', text)
        at = int(match[1]) if match else None
        stored = query('vm/qeval', REALM + '.demoPrice')
        dollar = bool(re.fullmatch(r'\(100000000 uint64\)\s*', stored))
        record['reconciliation'].update(stored_height=at, stored_dollar=dollar)
    if dollar and at is not None and at > intent['before_height']:
        pending.unlink()
        record['state'] = 'prior refresh observed; no new transaction'
        record['message'] = 'Prior Demo refresh height verified on-chain; pending intent cleared; no new transaction.'
        return
    raise Refused('earlier refresh is unresolved; no new transaction. Inspect ' + str(pending)
                  + ' and run --reconcile after checking the chain; do not blindly delete the intent')

def command(args):
    return [args.gnokey, 'maketx', 'call', '-home', str(args.keybase),
            '-insecure-password-stdin', '-pkgpath', REALM, '-func', 'SetDemoPrice',
            '-args', '100000000', '-gas-fee', '25000ugnot', '-gas-wanted', '20000000',
            '-max-deposit', '10000ugnot', '-simulate', 'skip', '-chainid', 'onyx-1',
            '-remote', RPC, '-broadcast', 'imara-dev']

def refresh(args, record, run=None):
    run = subprocess.run if run is None else run
    if args.submit and os.environ.get('GITHUB_ACTIONS') == 'true':
        raise Refused('imara-dev signing is LOCAL ONLY; never put this key in GitHub')
    pending = args.state_dir / 'pending.json'
    if pending.exists():
        reconcile(pending, record)
        return
    if args.reconcile:
        record.update(state='no pending intent', message='No pending Demo transaction to reconcile.')
        return
    if not schedule.active_window():
        record.update(state='paused', message='Demo refresh paused outside approved UTC windows.')
        return
    status = chain_status(record)
    record['before_height'] = int(status['sync_info']['latest_block_height'])
    if not args.submit:
        record.update(state='read only', price=price(), message='Read-only Demo observation; no signing.')
        return
    password_file = args.password_file
    if (not password_file.is_file() or password_file.is_symlink()
            or password_file.stat().st_mode & 0o077):
        raise Refused('Demo passphrase must be a private regular file (mode 0600)')
    password = password_file.read_text().strip()
    if not password or '\n' in password:
        raise Refused('invalid local passphrase file')
    listing = run([args.gnokey, 'list', '-home', str(args.keybase)],
                  capture_output=True, text=True, timeout=15, env=clean_environment())
    if listing.returncode or f'imara-dev (local) - addr: {ADDRESS} ' not in listing.stdout:
        raise Refused('local imara-dev key does not match the approved address')
    schedule.require_window()
    args_list = command(args)
    record.update(state='broadcast intent', command=args_list, max_cost_ugnot=FEE + DEPOSIT)
    print('Demo3 $1 refresh command: ' + ' '.join(args_list), flush=True)
    print('Maximum cost: 0.035 GNOT (0.025 gas + 0.01 storage).', flush=True)
    for attempt in range(3):
        schedule.require_window()
        write_json(pending, {'at': record['at'], 'before_height': record['before_height'],
                             'command': args_list, 'max_cost_ugnot': FEE + DEPOSIT})
        try:
            result = run(args_list, input=password + '\n', text=True, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, timeout=90, env=clean_environment())
        except subprocess.TimeoutExpired:
            raise Refused('transaction timed out; pending intent retained; no automatic retry') from None
        output = result.stdout.replace(password, '[REDACTED]')
        record.update(exit_code=result.returncode, output=output)
        if not result.returncode or not account_read_failed_before_broadcast(output):
            break
        record.setdefault('prebroadcast_account_failures', []).append(output)
        pending.unlink()
        if attempt == 2:
            raise Refused('account read failed before broadcast after 3 attempts; no transaction sent')
        print('Account read failed BEFORE signing/broadcast; retrying only this proven prebroadcast failure.', flush=True)
        time.sleep(2 ** (attempt + 1))
    match = re.search(r'TX HASH:\s*(\S+)', output)
    height = re.search(r'HEIGHT:\s*(\d+)', output)
    if result.returncode or 'OK!' not in output or not match or not height:
        raise Refused('transaction not confirmed; pending intent retained; reconcile before retry')
    record.update(tx_hash=match[1], tx_height=int(height[1]))
    write_json(pending, {'at': record['at'], 'before_height': record['before_height'],
                        'command': args_list, 'tx_hash': match[1], 'tx_height': int(height[1])})
    observed = confirmed_price(record['tx_height'])
    record['price_after'] = observed
    pending.unlink()
    record.update(state='success', message=f'Demo3 refreshed to $1 at height {height[1]}; tx {match[1]}')

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--submit', action='store_true')
    mode.add_argument('--reconcile', action='store_true', help='read-only; never resends an uncertain transaction')
    parser.add_argument('--gnokey', default=str(Path.home() / '.gno/bin/gnokey'))
    parser.add_argument('--keybase', type=Path, default=Path.home() / '.config/gno')
    parser.add_argument('--password-file', type=Path, default=Path.home() / '.config/imara-onyx/imara-dev.passphrase')
    parser.add_argument('--state-dir', type=Path, default=STATE)
    args = parser.parse_args(argv)
    args.state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    runs = args.state_dir / 'runs'
    runs.mkdir(exist_ok=True, mode=0o700)
    now = datetime.now(timezone.utc)
    record = {'at': now.isoformat(), 'pid': os.getpid(), 'state': 'started', 'realm': REALM}
    log = runs / (now.strftime('%Y%m%dT%H%M%S.%fZ') + '-' + str(os.getpid()) + '.json')
    write_json(log, record)
    lock_fd = os.open(args.state_dir / 'refresh.lock', os.O_WRONLY | os.O_CREAT, 0o600)
    code = 0
    def interrupted(signum, frame):
        raise InterruptedError('terminated; inspect any pending intent before retry')
    signal.signal(signal.SIGTERM, interrupted)
    try:
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            record.update(state='already running', message='Demo refresh already running; no duplicate signing.')
        else:
            refresh(args, record)
    except Exception as error:
        record.update(state='failed', message='DEMO REFRESH FAILED: ' + str(error))
        code = 1
    finally:
        os.close(lock_fd)
        record['finished_at'] = datetime.now(timezone.utc).isoformat()
        write_json(log, record)
        fd = os.open(args.state_dir / 'demo-feed.log', os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, 'a') as output:
            output.write(record['finished_at'] + ' ' + record.get('message', record['state']) + ' [' + str(log) + ']\n')
        print(record.get('message', record['state']) + '\nRun log: ' + str(log),
              file=sys.stderr if code else sys.stdout, flush=True)
    return code

if __name__ == '__main__':
    sys.exit(main())
