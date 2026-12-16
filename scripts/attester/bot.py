#!/usr/bin/env python3
"""Fetch a fresh market quorum and optionally attest on Onyx. No saved-price input."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_DOWN
from datetime import datetime
import json
import os
from pathlib import Path
import re
import select
import subprocess
import sys
import time
from urllib.parse import urlencode
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import schedule
from posting import MAX_AGE_BLOCKS, parse_submissions, posting_plan

RPC = 'https://rpc.onyx.testnets.gno.land:443'
CHAIN = 'onyx-1'
REALM = 'gno.land/r/g1sp8hfpueqz79vydmjya3kzk5rx7pen2pu5nwt0/clarion/oracle/v3'
SYMBOL = 'GNOT/USD'
KEYS = (
    ('imara-attester-1', 'g1ad2t233d3gqs063zq0l8ktuvz5yu3ccuz7kjdk'),
    ('imara-attester-2', 'g10z3eszwh5f6plc36fs4qqadv9e98vxlyx7zgun'),
    ('imara-attester-3', 'g1ykut7qhdk6v5jf8ze9rn6hp3v8qmdpll8xfz2p'),
)
# Onyx Clarion v3 Submit used 17.0M-18.9M gas until Dec 16, then 20.0M+ (out of gas at the
# old 20M limit). 40M leaves room to grow; unused gas is not charged beyond the fee below.
GAS_WANTED = 40_000_000
SUBMISSION_FEE = 50000  # minimum gas price 0.001 ugnot/gas: 40000 at 40M gas, plus 25% margin
STORAGE_ALLOWANCE = 600000  # measured 512200–512800; budget includes storage
RUNS_PER_DAY = schedule.RUNS_PER_DAY
MIN_RUNWAY_DAYS = 1
MAX_SOURCE_AGE = 300
MAX_BATCH_AGE = 120
MAX_DIVERGENCE = Decimal('0.03')
CG = 'https://api.coingecko.com/api/v3'
KRAKEN = 'https://api.kraken.com/0/public'
SOURCE_ATTEMPTS = 3  # a rate-limited or briefly down source is asked again, never replaced by an old quote
SOURCE_MAX_WAIT = 8
RECONCILE_READS = 4  # an Onyx broadcast timeout often still lands: look before retrying
RECONCILE_WAIT = 4
UNCERTAIN_BROADCAST = ('timeout', 'timed out', 'deadline exceeded', 'connection reset',
                       'eof', 'bad gateway', 'service unavailable')

class Refused(RuntimeError):
    pass

def emit(event, **data):
    print(json.dumps({'event': event, **data}, default=str), flush=True)

def fetch_json(url):
    req = Request(url, headers={'User-Agent': 'Imara-testnet-attester/1.0',
                               'Cache-Control': 'no-cache', 'Pragma': 'no-cache'})
    with urlopen(req, timeout=15) as response:
        raw = response.read(2_000_001)
    if len(raw) > 2_000_000:
        raise Refused('oversized API response')
    return json.loads(raw, parse_float=Decimal)

def transient_source_error(error):
    if isinstance(error, HTTPError):
        return error.code == 429 or error.code >= 500
    return isinstance(error, (URLError, TimeoutError, ConnectionError))

def source_retry_wait(error, attempt):
    wait = 2 ** attempt
    if isinstance(error, HTTPError) and error.headers is not None:
        try:
            wait = int(error.headers.get('Retry-After', wait))
        except (TypeError, ValueError):
            pass
    return max(1, min(wait, SOURCE_MAX_WAIT))

def fetch_source_json(url, fetch=None, sleep=None):
    """Fetch a price source, asking again after a rate limit or brief outage.
    Every answer still passes the same identity and freshness checks."""
    fetch, sleep = fetch or fetch_json, sleep or time.sleep
    for attempt in range(1, SOURCE_ATTEMPTS + 1):
        try:
            return fetch(url)
        except Exception as error:
            if attempt == SOURCE_ATTEMPTS or not transient_source_error(error):
                raise
            wait = source_retry_wait(error, attempt)
            emit('source_retry', endpoint=url, attempt=attempt, reason=str(error), wait_seconds=wait)
            sleep(wait)

def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise Refused('invalid number')
    try:
        result = Decimal(value)
    except InvalidOperation:
        raise Refused('invalid number') from None
    if not result.is_finite() or result <= 0:
        raise Refused('nonpositive or nonfinite number')
    return result

@dataclass(frozen=True)
class Quote:
    source: str
    usd: Decimal
    updated_at: Decimal
    endpoint: str

    def check_fresh(self, now):
        age = Decimal(str(now)) - self.updated_at
        if age > MAX_SOURCE_AGE or age < -30:
            raise Refused(self.source + ': stale or future-dated quote')
        number(self.usd)
        number(self.updated_at)

def coingecko(fetch=fetch_source_json):
    meta = fetch(CG + '/coins/gno-land?localization=false&tickers=false&market_data=false&community_data=false&developer_data=false')
    if (meta.get('id'), meta.get('symbol'), meta.get('name')) != ('gno-land', 'gnot', 'Gno.land'):
        raise Refused('CoinGecko asset identity mismatch')
    if 'https://gno.land/' not in meta.get('links', {}).get('homepage', []):
        raise Refused('CoinGecko official homepage mismatch')
    url = CG + '/simple/price?ids=gno-land&vs_currencies=usd&include_last_updated_at=true'
    data = fetch(url)['gno-land']
    return Quote('CoinGecko', number(data['usd']), number(data['last_updated_at']), url)

def kraken(fetch=fetch_source_json):
    listing = fetch(KRAKEN + '/AssetPairs?pair=GNOTUSD')
    if listing.get('error') or len(listing.get('result', {})) != 1:
        raise Refused('Kraken GNOT/USD listing unavailable')
    pair, meta = next(iter(listing['result'].items()))
    if (meta.get('wsname'), meta.get('altname'), meta.get('base'), meta.get('quote')) not in (
        ('GNOT/USD', 'GNOTUSD', 'GNOT', 'ZUSD'), ('GNOT/USD', 'GNOTUSD', 'GNOT', 'USD')):
        raise Refused('Kraken asset or quote identity mismatch')
    if meta.get('status') != 'online':
        raise Refused('Kraken market is not online')
    url = KRAKEN + '/Trades?pair=GNOTUSD&count=1'
    data = fetch(url)
    if data.get('error') or pair not in data.get('result', {}):
        raise Refused('Kraken trades unavailable')
    trade = data['result'][pair][-1]
    return Quote('Kraken', number(trade[0]), number(trade[2]), url)

def coinmarketcap(fetch=fetch_source_json):
    # CMC currency ID 2781 is USD. This public website endpoint requires no key.
    url = 'https://api.coinmarketcap.com/data-api/v3/cryptocurrency/detail?slug=gno-land&convertId=2781'
    raw = fetch(url)
    if str(raw.get('status', {}).get('error_code')) != '0':
        raise Refused('CoinMarketCap API error')
    data = raw['data']
    if (data.get('id'), data.get('slug'), data.get('symbol'), data.get('name')) != (40890, 'gno-land', 'GNOT', 'Gno.land'):
        raise Refused('CoinMarketCap asset identity mismatch')
    if data.get('status') != 'active' or 'https://gno.land/' not in data.get('urls', {}).get('website', []):
        raise Refused('CoinMarketCap listing inactive or homepage mismatch')
    updated = datetime.fromisoformat(data['latestUpdateTime'].replace('Z', '+00:00'))
    if updated.tzinfo is None:
        raise Refused('CoinMarketCap timestamp lacks timezone')
    return Quote('CoinMarketCap', number(data['statistics']['price']),
                 Decimal(str(updated.timestamp())), url)

def consensus(quotes, now):
    if len(quotes) < 2 or len({q.source for q in quotes}) != len(quotes):
        raise Refused('need at least two distinct fresh public sources')
    for q in quotes:
        q.check_fresh(now)
    _, retained, _ = filter_quotes(quotes)
    if len(retained) < 2:
        raise Refused('need at least two distinct sources within 3% of the median; split refused')
    median = median_price(retained)
    if any(abs(q.usd - median) > median * MAX_DIVERGENCE for q in retained):
        raise Refused('retained sources diverge more than 3% from the final median')
    fixed = int((median * 100_000_000).to_integral_value(rounding=ROUND_DOWN))
    if not 10_000 <= fixed <= 1_000_000_000_000:
        raise Refused('price outside Imara sane range')
    return median, fixed

def median_price(quotes):
    prices = sorted(q.usd for q in quotes)
    n = len(prices)
    return prices[n // 2] if n % 2 else (prices[n // 2 - 1] + prices[n // 2]) / 2

def filter_quotes(quotes):
    median = median_price(quotes)
    retained = [q for q in quotes if abs(q.usd - median) <= median * MAX_DIVERGENCE]
    dropped = [q for q in quotes if q not in retained]
    return median, retained, dropped

def collect(sources=None):
    quotes, errors = [], {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {pool.submit(fn): name for name, fn in (sources or {'CoinGecko': coingecko, 'CoinMarketCap': coinmarketcap, 'Kraken': kraken}).items()}
        for job in as_completed(jobs):
            name = jobs[job]
            try:
                q = job.result()
                emit('provider_quote', **q.__dict__)
                q.check_fresh(time.time())
                quotes.append(q)
            except Exception as error:
                errors[name] = str(error)
    quotes.sort(key=lambda q: q.source)
    emit('sources', quotes=[q.__dict__ for q in quotes], errors=errors)
    if quotes:
        initial, retained, dropped = filter_quotes(quotes)
        emit('source_filter', initial_median_usd=initial,
             retained=[q.source for q in retained],
             dropped=[dict(q.__dict__, deviation_percent=abs(q.usd - initial) / initial * 100,
                           reason='more than 3% from initial median') for q in dropped])
    median, fixed = consensus(quotes, time.time())
    emit('market_consensus', median_usd=median, price_8_decimals=fixed,
         divergence_percent=(max(q.usd for q in quotes) / min(q.usd for q in quotes) - 1) * 100,
         rounding='floor', fetched_at=int(time.time()))
    return quotes, median, fixed

def rpc_read(path, label):
    for attempt in range(3):
        try:
            return fetch_json(RPC + path)
        except (OSError, URLError) as error:
            emit('rpc_read_failed', request=label, attempt=attempt + 1, reason=str(error))
            if attempt == 2:
                raise Refused(label + ': Onyx RPC read failed after three attempts') from None
            time.sleep(2 ** attempt)

def rpc_query(expression):
    path = '/abci_query?' + urlencode({'path': json.dumps('vm/qeval'),
                                       'data': '0x' + (REALM + '.' + expression).encode().hex()})
    raw = rpc_read(path, expression)
    response = raw['result']['response']
    base = response.get('ResponseBase', response)
    if base.get('Error') or base.get('error'):
        raise Refused('Clarion query failed')
    encoded = base.get('Data') or base.get('data')
    if not encoded:
        raise Refused('empty Clarion query response')
    return base64.b64decode(encoded, validate=True).decode()

def ints(text):
    return [int(v) for v in re.findall(r'\((-?\d+) int(?:64)?\)', text)]

def clean_environment():
    return {k: v for k, v in os.environ.items()
            if not k.startswith(('IMARA_ATTESTER_', 'IMARA_DEMO_'))}

def require_runway(balance, name):
    required = (SUBMISSION_FEE + STORAGE_ALLOWANCE) * RUNS_PER_DAY * MIN_RUNWAY_DAYS
    if balance < required:
        raise Refused(f'{name}: LOW GAS RUNWAY: {balance} ugnot; need {required} for 1 day')
    return balance // ((SUBMISSION_FEE + STORAGE_ALLOWANCE) * RUNS_PER_DAY)

def read_bank_balance(address):
    label = 'bank/balances/' + address
    path = '/abci_query?' + urlencode({'path': json.dumps(label)})
    raw = rpc_read(path, label)
    response = raw['result']['response']
    base = response.get('ResponseBase', response)
    encoded = base.get('Data') or base.get('data')
    if base.get('Error') or base.get('error') or not encoded:
        raise Refused(label + ': bank query failed or empty response')
    try:
        coins = json.loads(base64.b64decode(encoded, validate=True).decode())
    except (ValueError, UnicodeError):
        raise Refused(label + ': invalid bank response') from None
    if not isinstance(coins, str):
        raise Refused(label + ': invalid bank coin string')
    if coins == '':
        return 0
    amounts = {}
    for coin in coins.split(','):
        match = re.fullmatch(r'([0-9]+)([a-zA-Z][a-zA-Z0-9/_-]*)', coin)
        if not match or match[2] in amounts:
            raise Refused(label + ': invalid or duplicate bank denomination')
        amounts[match[2]] = int(match[1])
    return amounts.get('ugnot', 0)

def check_runways(gnokey, keybase, allow_low=False):
    balances = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {name: pool.submit(read_bank_balance, address) for name, address in KEYS}
        values = {name: job.result() for name, job in jobs.items()}
    for name, _ in KEYS:
        balance = values[name]
        try:
            days = require_runway(balance, name)
        except Refused as error:
            if not allow_low:
                raise
            emit('LOW_GAS_RUNWAY', key=name, reason=str(error),
                 action='submit fresh quorum, then fail the run')

            days = balance // ((SUBMISSION_FEE + STORAGE_ALLOWANCE) * RUNS_PER_DAY)
        emit('gas_runway', key=name, balance_ugnot=balance, days=days,
             fee_ugnot=SUBMISSION_FEE, runs_per_day=RUNS_PER_DAY)
        balances[name] = balance
    return balances

def preflight(gnokey, keybase):
    with ThreadPoolExecutor(max_workers=5) as pool:
        status_job = pool.submit(rpc_read, '/status', 'chain status')
        params_job = pool.submit(rpc_query, 'GetParams()')
        attester_jobs = {name: pool.submit(rpc_query, 'GetAttester(' + json.dumps(address) + ')')
                         for name, address in KEYS}
        status = status_job.result()['result']
        params = params_job.result()
        attesters = {name: job.result() for name, job in attester_jobs.items()}
    if status['node_info']['network'] != CHAIN or status['sync_info']['catching_up']:
        raise Refused('RPC is on the wrong chain or catching up')
    values = ints(params)
    if len(values) != 13 or values[0] != MAX_AGE_BLOCKS or values[1] != 3 or values[2] <= 0:
        raise Refused('unexpected Clarion parameters')
    if '(true bool)' in params:
        raise Refused('Clarion has pending parameter changes; review before posting')
    listing = subprocess.run([gnokey, 'list', '-home', str(keybase)], capture_output=True, text=True,
                             timeout=15, env=clean_environment())
    if listing.returncode:
        raise Refused('unable to inspect keybase')
    for name, address in KEYS:
        if f'{name} (local) - addr: {address} ' not in listing.stdout:
            raise Refused(name + ': key does not match expected testnet address')
        text = attesters[name]
        state = ints(text)
        if len(state) != 4 or '(true bool)' not in text or state[0] < values[2] or state[1] != 0:
            raise Refused(name + ': stake missing, insufficient, or unbonding')
    low = check_runways(gnokey, keybase, allow_low=True)
    emit('preflight', active_params=params)
    return low

def load_passwords(directory):
    passwords = {}
    for name, _ in KEYS:
        p = directory / (name + '.passphrase')
        if not p.is_file() or p.is_symlink() or p.stat().st_mode & 0o077:
            raise Refused('passphrase files must be private regular files')
        value = p.read_text().strip()
        if not value or '\n' in value:
            raise Refused('empty or invalid key passphrase')
        passwords[name] = value
    return passwords

def broadcast_uncertain(output):
    lowered = output.lower()
    return any(marker in lowered for marker in UNCERTAIN_BROADCAST)

def find_landed_attestation(address, fixed, after_height, sleep=None):
    """After an uncertain broadcast, read Clarion for this key's new sample at this price."""
    sleep = sleep or time.sleep
    for attempt in range(1, RECONCILE_READS + 1):
        sleep(RECONCILE_WAIT)
        try:
            _, samples = read_posting_state()
        except (Refused, ValueError, KeyError) as error:
            emit('reconcile_read_failed', address=address, attempt=attempt, reason=str(error))
            continue
        sample = samples.get(address)
        if sample and sample.price == fixed and sample.height > after_height:
            return sample
    return None

def check_batch(quotes, fixed, started, window=True):
    if window:
        try:
            schedule.require_window()
        except schedule.Paused as error:
            raise Refused(str(error)) from None
    if time.monotonic() - started > MAX_BATCH_AGE:
        raise Refused('in-memory quote batch expired; fetch again')
    _, current = consensus(quotes, time.time())
    if fixed != current:
        raise Refused('quote batch changed')

def submit(gnokey, keybase, passwords, quotes, fixed, started, balances=None, decisions=None):
    for name, address in KEYS:
        try:
            schedule.require_window()
        except schedule.Paused as error:
            raise Refused(str(error)) from None
        if decisions is not None and decisions[name]['decision'] == 'skip':
            emit('submission_skipped', **decisions[name], cost_ugnot=0)
            continue
        balance = balances.get(name) if balances is not None else None
        if balance is not None and balance < SUBMISSION_FEE:
            emit('submission_skipped', key=name, reason='balance cannot pay this submission gas fee')
            continue
        command = [gnokey, 'maketx', 'call', '-home', str(keybase), '-insecure-password-stdin',
                   '-pkgpath', REALM, '-func', 'Submit', '-args', SYMBOL, '-args', str(fixed),
                   '-gas-fee', str(SUBMISSION_FEE) + 'ugnot', '-gas-wanted', str(GAS_WANTED),
                   '-max-deposit', str(STORAGE_ALLOWANCE) + 'ugnot', '-simulate', 'skip',
                   '-chainid', CHAIN, '-remote', RPC, '-broadcast', name]
        if balance is not None:
            deposit_limit = min(STORAGE_ALLOWANCE, balance - SUBMISSION_FEE)
            command[command.index('-max-deposit') + 1] = str(deposit_limit) + 'ugnot' if deposit_limit else ''
        # Only a broadcast whose outcome is unknown is retried, once, and only after reading the
        # chain shows the first one did not land. Each attempt re-checks window, age and quorum.
        for attempt in (1, 2):
            check_batch(quotes, fixed, started, window=attempt > 1)
            emit('submission_intent', key=name, attempt=attempt, command=command,
                 gas_fee_ugnot=SUBMISSION_FEE, gas_wanted=GAS_WANTED,
                 max_deposit_ugnot=STORAGE_ALLOWANCE if balance is None else min(STORAGE_ALLOWANCE, balance - SUBMISSION_FEE))
            try:
                result = subprocess.run(command, input=passwords[name] + '\n', text=True,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                        timeout=90, env=clean_environment())
            except subprocess.TimeoutExpired:
                raise Refused(name + ': transaction timed out; reconcile on-chain before retrying') from None
            output, returncode = result.stdout, result.returncode
            for secret in passwords.values():
                output = output.replace(secret, '[REDACTED]')
            match = re.search(r'TX HASH:\s*(\S+)', output)
            emit('submit', key=name, attempt=attempt, price_8_decimals=fixed, output=output,
                 tx_hash=match.group(1) if match else None, exit_code=returncode)
            if returncode and any(message in output.lower() for message in (
                'not enough deposit to cover the storage usage', 'insufficient coins', 'insufficient funds',
                'insufficient account funds', 'insufficientcoinserror')):
                emit('submission_skipped', key=name, reason='balance cannot pay actual submission storage/gas')
                break
            if returncode == 0 and 'OK!' in output and match is not None:
                break
            if decisions is None or not broadcast_uncertain(output):
                raise Refused(name + ': transaction not confirmed; no automatic retry')
            landed = find_landed_attestation(address, fixed, decisions[name]['observed_height'])
            if landed:
                emit('submission_confirmed_on_chain', key=name, price_8_decimals=landed.price,
                     height=landed.height, reason='broadcast reply was lost but the attestation landed')
                break
            if attempt == 2:
                raise Refused(name + ': broadcast outcome unknown twice and no new attestation on chain')
            emit('submission_retry', key=name, reason='broadcast outcome unknown and no new attestation on chain')

def read_posting_state():
    with ThreadPoolExecutor(max_workers=2) as pool:
        status_job = pool.submit(rpc_read, '/status', 'posting decision chain status')
        samples_job = pool.submit(rpc_query, 'GetSubmissions("GNOT/USD")')
        status = status_job.result()['result']
        samples = parse_submissions(samples_job.result())
    if status['node_info']['network'] != CHAIN or status['sync_info']['catching_up']:
        raise Refused('posting decision RPC is on the wrong chain or catching up')
    height = int(status['sync_info']['latest_block_height'])
    if height <= 0:
        raise Refused('invalid posting decision chain height')
    return height, samples

def verify_snapshot(fixed, decisions=None):
    with ThreadPoolExecutor(max_workers=2) as pool:
        price_job = pool.submit(rpc_query, 'GetPrice("GNOT/USD")')
        state_job = pool.submit(read_posting_state)
        text = price_job.result()
        height, samples = state_job.result()
    emit('oracle_result', get_price=text, observed_height=height,
         submissions={address: sample.__dict__ for address, sample in samples.items()})
    values = ints(text)
    if len(values) != 2 or values[0] <= 0 or values[1] < 3 or '(true bool)' not in text:
        raise Refused('Clarion does not report a price with at least three fresh attesters')
    for name, address in KEYS:
        sample = samples.get(address)
        expected = decisions[name]['sample_price'] if decisions and decisions[name]['decision'] == 'skip' else fixed
        if not sample or sample.price != expected or not 0 <= height - sample.height <= MAX_AGE_BLOCKS:
            raise Refused(name + ': expected attestation missing from fresh submissions')
        if decisions and decisions[name]['decision'] == 'skip' and sample.height != decisions[name]['sample_height']:
            raise Refused(name + ': skipped attestation changed during verification')


def verify(fixed, decisions=None):
    # A confirmed broadcast can precede the RPC's next queryable state snapshot.
    # Retry reads only; never repeat a transaction to repair a delayed read.
    for attempt in range(3):
        try:
            verify_snapshot(fixed, decisions=decisions)
            return
        except Refused as error:
            if attempt == 2:
                raise
            emit('verification_read_retry', attempt=attempt + 1, reason=str(error))
            time.sleep(2 ** (attempt + 1))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--submit', action='store_true', help='fetch fresh data and submit from all three keys')
    parser.add_argument('--plan', action='store_true', help='read-only per-signer post/skip preview')
    parser.add_argument('--review', action='store_true', help='wait up to 60 seconds for SUBMIT on stdin after printing prices')
    parser.add_argument('--gnokey', default='gnokey')
    parser.add_argument('--keybase', type=Path, default=Path.home() / '.config/gno')
    parser.add_argument('--password-dir', type=Path, default=Path.home() / '.config/imara-onyx/attesters')
    args = parser.parse_args(argv)
    try:
        if args.review and not args.submit:
            raise Refused('--review requires --submit')
        if args.submit:
            schedule.require_window()
            balances = preflight(args.gnokey, args.keybase) or {}
            threshold = (SUBMISSION_FEE + STORAGE_ALLOWANCE) * RUNS_PER_DAY * MIN_RUNWAY_DAYS
            low_runway = [name for name, balance in balances.items() if balance < threshold]
        started = time.monotonic()
        quotes, _, fixed = collect()
        decisions = None
        if args.submit or args.plan:
            height, samples = read_posting_state()
            decisions = posting_plan(KEYS, fixed, height, samples)
            for decision in decisions.values():
                emit('posting_decision', **decision)
        if args.submit:
            if args.review:
                emit('review_required', instruction='Enter SUBMIT within 60 seconds; no price posted yet')
                if not select.select([sys.stdin], [], [], 60)[0] or sys.stdin.readline().strip() != 'SUBMIT':
                    raise Refused('review gate not satisfied')
            posting = any(d['decision'] == 'post' for d in decisions.values())
            passwords = load_passwords(args.password_dir) if posting else {}
            submit(args.gnokey, args.keybase, passwords, quotes, fixed, started, balances=balances, decisions=decisions)
            verify(fixed, decisions=decisions)
            emit('round_decision', posts=sum(d['decision'] == 'post' for d in decisions.values()),
                 skips=sum(d['decision'] == 'skip' for d in decisions.values()),
                 all_skip_cost_ugnot=0 if not posting else None)
            if low_runway and posting:
                # The fresh quorum is on chain, so the run succeeds; the shortfall is a warning.
                message = 'LOW GAS RUNWAY: fresh quorum submitted; fund ' + ', '.join(low_runway)
                emit('low_gas_runway_warning', keys=low_runway, reason=message)
                print('::warning title=Low attester gas::' + message, flush=True)
        else:
            emit('dry_run', submitted=False)
        return 0
    except Exception as error:
        emit('refused', reason=str(error))
        return 1

if __name__ == '__main__':
    sys.exit(main())
