#!/usr/bin/env python3
"""Run one gnokey transaction against a LOCAL gno.land node and record it.

Local rehearsal only: refuses any remote other than 127.0.0.1/localhost and
any chain ID other than rehearsal-local. Keys live in a throwaway keybase
outside the repository; the local passphrase comes from IMARA_LOCAL_PW.

Usage: run_step.py <label> <key> <gnokey maketx args...>
Appends one JSON line to $IMARA_LOCAL_EVIDENCE/receipts.jsonl and saves the
raw output to $IMARA_LOCAL_EVIDENCE/logs/<label>.log.
"""
import json, os, re, subprocess, sys, time, urllib.request

REMOTE = os.environ.get('IMARA_LOCAL_REMOTE', 'http://127.0.0.1:26657')
CHAIN = 'rehearsal-local'
GNOKEY = os.environ.get('GNOKEY', 'gnokey')
HOME = os.environ['IMARA_LOCAL_KEYS']
OUT = os.environ['IMARA_LOCAL_EVIDENCE']

if not re.match(r'^http://(127\.0\.0\.1|localhost):\d+$', REMOTE):
    sys.exit('refusing non-local remote ' + REMOTE)


def address(key):
    out = subprocess.run([GNOKEY, 'list', '-home', HOME], capture_output=True, text=True, check=True).stdout
    for line in out.splitlines():
        m = re.match(r'\d+\. (\S+) \(local\) - addr: (g1\w+)', line)
        if m and m.group(1) == key:
            return m.group(2)
    raise SystemExit('unknown key ' + key)


def balance(addr):
    url = REMOTE + '/abci_query?path=%22bank/balances/' + addr + '%22'
    import base64
    data = json.load(urllib.request.urlopen(url))['result']['response']['ResponseBase']['Data']
    text = base64.b64decode(data).decode() if data else '""'
    m = re.search(r'(\d+)ugnot', text)
    return int(m.group(1)) if m else 0


def main():
    label, key, *args = sys.argv[1:]
    os.makedirs(os.path.join(OUT, 'logs'), exist_ok=True)
    who = address(key)
    watch = {k: address(k) for k in os.environ.get('IMARA_WATCH', '').split(',') if k}
    before = balance(who)
    watch_before = {k: balance(a) for k, a in watch.items()}
    cmd = [GNOKEY, 'maketx', *args, '-insecure-password-stdin', '-chainid', CHAIN,
           '-remote', REMOTE, '-home', HOME, '-broadcast', key]
    started = time.time()
    proc = subprocess.run(cmd, input=os.environ['IMARA_LOCAL_PW'] + '\n', capture_output=True, text=True)
    after = balance(who)
    watch_change = {k: balance(a) - watch_before[k] for k, a in watch.items()}
    raw = proc.stdout + proc.stderr
    with open(os.path.join(OUT, 'logs', label + '.log'), 'w') as f:
        f.write('$ ' + ' '.join(cmd) + '\n' + raw)
    def grab(pattern, cast=str):
        m = re.search(pattern, raw)
        return cast(m.group(1)) if m else None
    fee = None
    for i, a in enumerate(args):
        if a == '-gas-fee':
            fee = int(args[i + 1].rstrip('ugnot'))
    sent = 0
    for i, a in enumerate(args):
        if a == '-send' and args[i + 1]:
            sent = int(args[i + 1].rstrip('ugnot'))
    record = {
        'label': label, 'signer': key, 'signer_address': who,
        'msg': args[0], 'ok': proc.returncode == 0 and 'TX HASH' in raw,
        'gas_wanted': grab(r'GAS WANTED:\s+(\d+)', int),
        'gas_used': grab(r'GAS USED:\s+(\d+)', int),
        'height': grab(r'HEIGHT:\s+(\d+)', int),
        'storage_delta_bytes': grab(r'STORAGE DELTA:\s+(-?\d+) bytes', int),
        'storage_fee_ugnot': grab(r'STORAGE FEE:\s+(\d+)ugnot', int),
        'tx_hash': grab(r'TX HASH:\s+(\S+)'),
        'gas_fee_offered_ugnot': fee, 'sent_ugnot': sent,
        'signer_balance_before_ugnot': before, 'signer_balance_after_ugnot': after,
        'signer_balance_change_ugnot': after - before,
        'watched_balance_change_ugnot': watch_change,
        'seconds': round(time.time() - started, 2),
        'error': None if proc.returncode == 0 else raw.strip().splitlines()[-1][:300] if raw.strip() else 'exit %d' % proc.returncode,
    }
    with open(os.path.join(OUT, 'receipts.jsonl'), 'a') as f:
        f.write(json.dumps(record) + '\n')
    print(json.dumps(record))
    return 0 if record['ok'] else 1

if __name__ == '__main__':
    sys.exit(main())
