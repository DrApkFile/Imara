#!/usr/bin/env python3
"""Measure the last 48h of Onyx feed receipts. Public reads only; never signs."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import sys
import time
from urllib.request import Request, urlopen

import bot
import schedule
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'gnoswap'))
from read import fetch as _fetch, status, ONYX
from verify_onyx import fields, coin_amount

DEMO_OWNER = 'g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh'
DEMO = 'gno.land/r/' + DEMO_OWNER + '/imara/demo3'
ACCOUNTS = (*bot.KEYS, ('imara-dev', DEMO_OWNER))
INDEXER = 'https://indexer.onyx.testnets.gno.land/graphql/query'

def fetch(url):
    for attempt in range(5):
        try:
            time.sleep(0.35)
            return _fetch(url)
        except OSError as error:
            if attempt == 4: raise
            delay = max(2 ** (attempt+1), 10 if getattr(error, 'code', 0) == 429 else 0)
            print('Read-only RPC retry:', type(error).__name__, 'backoff', delay, flush=True)
            time.sleep(delay)

def stamp(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00'))

def indexed(query, absent_ok=False):
    for attempt in range(3):
        try:
            request = Request(INDEXER, data=json.dumps({'query': query}).encode(),
                              headers={'Content-Type': 'application/json', 'User-Agent': 'Imara-feed-receipts/1.0'})
            with urlopen(request, timeout=25) as response: raw = json.load(response)
            if absent_ok and (raw.get('data') or {}).get('getTransactions') is None and raw.get('errors') and all(error.get('message') == 'item not found in storage' and error.get('path') == ['getTransactions'] for error in raw['errors']):
                return {'getTransactions': None}
            if raw.get('errors') or not isinstance(raw.get('data'), dict):
                raise OSError('Indexer read unverifiable: ' + str(raw.get('errors')))
            return raw['data']
        except OSError:
            if attempt == 2: raise
            time.sleep(2 ** attempt)

def read_block(height, output):
    path = output / f'{height}-block.json'
    if path.exists(): return json.loads(path.read_text())
    raw = fetch(ONYX + '/block?height=' + str(height))
    header = raw['result']['block']['header']
    if header['chain_id'] != 'onyx-1' or int(header['height']) != height:
        raise ValueError('Wrong block/chain')
    path.write_text(json.dumps(raw, indent=2) + '\n')
    return raw

def first_height(at, end, output):
    low, high = 1, end
    while low < high:
        middle = (low + high) // 2
        header = read_block(middle, output)['result']['block']['header']
        if stamp(header['time']) < at: low = middle + 1
        else: high = middle
    return low

def candidates(start, end):
    selection = 'hash index block_height success messages{value{__typename ...on MsgCall{caller pkg_path func args send}}}'
    height, seen = start - 1, set()
    for _ in range(500):
        rows = indexed('{getTransactions(where:{block_height:{gt:' + str(height) + ',lt:' + str(end+1)
                       + '}},order:{heightAndIndex:ASC},limit:500){' + selection + '}}')['getTransactions'] or []
        if not rows: return
        last = rows[-1]['block_height']
        tail = indexed('{getTransactions(where:{block_height:{eq:' + str(last)
                       + '}},order:{heightAndIndex:ASC},limit:10000){' + selection + '}}')['getTransactions']
        if not tail or len(tail) >= 10000 or any(tx['block_height'] != last or tx['index'] != i for i, tx in enumerate(tail)):
            raise ValueError('Incomplete boundary block')
        rows = [tx for tx in rows if tx['block_height'] != last] + tail
        for tx in rows:
            if not height < tx['block_height'] <= end or tx['hash'] in seen:
                raise ValueError('Indexer cursor did not advance')
            seen.add(tx['hash'])
            calls = [message['value'] for message in tx['messages'] or []]
            matching = [call for call in calls if call.get('__typename') == 'MsgCall' and
                        ((call.get('caller') in dict(bot.KEYS).values() and call.get('pkg_path') == bot.REALM and call.get('func') == 'Submit') or
                         (call.get('caller') == DEMO_OWNER and call.get('pkg_path') == DEMO and call.get('func') == 'SetDemoPrice'))]
            if matching:
                if len(calls) != 1 or len(matching) != 1: raise ValueError('Cannot attribute multi-call fees')
                yield tx
        height = last
        print('Scanned feed history through block', height, flush=True)
    raise ValueError('Receipt scan incomplete')

def verify(tx, output):
    height, index = tx['block_height'], tx['index']
    block = read_block(height, output)
    result_path = output / f'{height}-results.json'
    if result_path.exists(): results = json.loads(result_path.read_text())
    else:
        results = fetch(ONYX + '/block_results?height=' + str(height))
        result_path.write_text(json.dumps(results, indent=2) + '\n')
    raw = base64.b64decode(block['result']['block']['data']['txs'][index], validate=True)
    digest = base64.b64encode(hashlib.sha256(raw).digest()).decode()
    if digest != tx['hash']: raise ValueError('Indexed transaction hash differs from block')
    decoded = fields(raw)
    if len(decoded[1]) != 1: raise ValueError('Multi-message transaction')
    message = fields(decoded[1][0])
    if message[1] != [b'/vm.m_call']: raise ValueError('Not MsgCall')
    call = fields(message[2][0]); text = lambda n: [value.decode() for value in call.get(n, [])]
    expected = tx['messages'][0]['value']
    if (text(1), text(4), text(5), text(6), text(2)) != ([expected['caller']], [expected['pkg_path']], [expected['func']], expected['args'] or [], [expected['send']] if expected['send'] else []):
        raise ValueError('Indexed call differs from included transaction bytes')
    if text(2): raise ValueError('Feed post unexpectedly sends native coins')
    fee = fields(decoded[2][0]); gas_fee = coin_amount(fee[2][0].decode())
    executed = results['result']['results']['deliver_tx'][index]
    base = executed['ResponseBase']; success = not base.get('Error')
    if success != expected_success(tx): raise ValueError('Indexed success differs from receipt')
    events = base.get('Events') or []
    storage = sum(coin_amount(event.get('fee_delta')) for event in events)
    refund = sum(coin_amount(event.get('fee_refund')) for event in events)
    return {'hash': digest, 'hash_hex': hashlib.sha256(raw).hexdigest(), 'height': height,
            'at': block['result']['block']['header']['time'], 'caller': expected['caller'],
            'realm': expected['pkg_path'], 'func': expected['func'], 'args': expected['args'],
            'success': success, 'error': base.get('Error'), 'gas_used': int(executed['GasUsed']),
            'gas_wanted': int(executed['GasWanted']), 'gas_fee_ugnot': gas_fee,
            'storage_fee_ugnot': storage, 'storage_refund_ugnot': refund,
            'net_cost_ugnot': gas_fee + storage - refund,
            'verified': 'block bytes + SHA256 + caller/func/args + deliver result + storage events'}

def receipt_for_hash(tx_hash, output, before_height=None, known_height=None):
    if len(base64.b64decode(tx_hash, validate=True)) != 32: raise ValueError('Invalid transaction hash')
    output.mkdir(parents=True, exist_ok=True)
    selection = 'hash index block_height success messages{value{__typename ...on MsgCall{caller pkg_path func args send}}}'
    if known_height is None:
        try:
            data = indexed('{getTransactions(where:{hash:{eq:'+json.dumps(tx_hash)+'}},limit:1){'+selection+'}}', absent_ok=True)
            rows = data['getTransactions']
            if rows:
                if len(rows) != 1 or rows[0]['hash'] != tx_hash: raise ValueError('Unexpected receipt hash')
                return verify(rows[0], output)
        except OSError:
            if before_height is None: raise
    if known_height is not None:
        heights = [known_height]
    elif before_height is not None:
        tip = int(status(ONYX, 'onyx-1')['sync_info']['latest_block_height'])
        if tip < before_height or tip-before_height > 1500:
            raise ValueError('Receipt fallback range is outside its 1500-block bound; explicit reconciliation needed')
        heights = []
        for first in range(before_height, tip+1, 20):
            meta = fetch(ONYX+'/blockchain?minHeight='+str(first)+'&maxHeight='+str(min(first+19, tip)))
            headers = [entry['header'] for entry in meta['result']['block_metas']]
            if {int(header['height']) for header in headers} != set(range(first, min(first+19, tip)+1)) or any(header['chain_id'] != 'onyx-1' for header in headers):
                raise ValueError('Incomplete/wrong-chain receipt block range')
            heights.extend(sorted(int(header['height']) for header in headers if int(header['num_txs']) > 0))
    else:
        return None
    for height in heights:
        block = read_block(height, output)
        for index, raw in enumerate(block['result']['block']['data']['txs'] or []):
            if base64.b64encode(hashlib.sha256(base64.b64decode(raw)).digest()).decode() != tx_hash: continue
            results_path = output/(str(height)+'-results.json')
            if results_path.exists(): results = json.loads(results_path.read_text())
            else:
                results = fetch(ONYX+'/block_results?height='+str(height))
                results_path.write_text(json.dumps(results, indent=2)+'\n')
            success = not results['result']['results']['deliver_tx'][index]['ResponseBase'].get('Error')
            tx = {'hash':tx_hash, 'index':index, 'block_height':height, 'success':success,
                  'messages':[{'value':{'caller':DEMO_OWNER, 'pkg_path':DEMO,
                              'func':'SetDemoPrice', 'args':['100000000'], 'send':''}}]}
            return verify(tx, output)
    return None


def expected_success(tx):
    if not isinstance(tx['success'], bool): raise ValueError('Invalid success flag')
    return tx['success']

def ceildiv(a, b):
    return -(-a // b)

def summarize(receipts, start, end, start_height, end_height):
    # Healthy 450-block heartbeat demand is a floor, so outages don't make
    # yesterday's spending look like enough money for a healthy future feed.
    seconds = int((end-start).total_seconds())
    remaining = max(0, int((schedule.PRIMARY_END-end).total_seconds()))
    active_seconds = max(1, int((end-max(start, schedule.PRIMARY_START)).total_seconds()))
    heartbeat_rate = ceildiv(86400 * (end_height-start_height), 450 * seconds)
    rows = []
    for name, address in ACCOUNTS:
        own = [r for r in receipts if r['caller'] == address]
        successful = [r for r in own if r['success']]
        if not successful: raise ValueError('No successful measured posts for ' + name)
        total = sum(r['net_cost_ugnot'] for r in own)
        unit = max(max(r['gas_fee_ugnot'] for r in own), ceildiv(total, len(successful)))
        recent_count = sum(stamp(r['at']) >= end-timedelta(days=1) for r in successful)
        observed_daily = max(ceildiv(len(successful)*86400, active_seconds), recent_count)
        planned_daily = 72 if address == DEMO_OWNER else max(observed_daily, heartbeat_rate)
        future_posts = ceildiv(remaining * planned_daily, 86400)
        projected = future_posts * unit
        buffered = ceildiv(projected * 120, 100)
        rows.append({'name': name, 'address': address, 'successful_posts': len(successful),
                     'failed_included_posts': len(own)-len(successful), 'gas_fee_ugnot': sum(r['gas_fee_ugnot'] for r in own),
                     'storage_fee_ugnot': sum(r['storage_fee_ugnot'] for r in own),
                     'storage_refund_ugnot': sum(r['storage_refund_ugnot'] for r in own),
                     'net_cost_ugnot': total, 'mean_gas_used': sum(r['gas_used'] for r in own)//len(own),
                     'min_gas_used': min(r['gas_used'] for r in own), 'max_gas_used': max(r['gas_used'] for r in own),
                     'mean_gas_fee_ugnot': ceildiv(sum(r['gas_fee_ugnot'] for r in own), len(own)),
                     'mean_net_storage_ugnot': ceildiv(sum(r['storage_fee_ugnot']-r['storage_refund_ugnot'] for r in own), len(own)),
                     'mean_cost_per_success_ugnot': ceildiv(total, len(successful)),
                     'min_success_cost_ugnot': min(r['net_cost_ugnot'] for r in successful),
                     'max_success_cost_ugnot': max(r['net_cost_ugnot'] for r in successful),
                     'observed_daily_posts': observed_daily, 'planned_daily_posts': planned_daily,
                     'projected_posts': future_posts, 'unit_budget_ugnot': unit,
                     'projected_cost_ugnot': projected, 'target_with_20_percent_buffer_ugnot': buffered})
    return {'version': 1, 'network': 'onyx-1', 'measured_from': start.isoformat(), 'measured_until': end.isoformat(),
            'from_height': start_height, 'through_height': end_height, 'cutoff_exclusive': schedule.PRIMARY_END.isoformat(),
            'heartbeat_daily_floor': heartbeat_rate, 'accounts': rows,
            'forecast': 'Measured net cost including failed included fees; max observed 24h/active-48h rate, floored at healthy 450-block heartbeat demand. Demo 72/day. 20% reserve; not every trigger is assumed paid. Market volatility can exceed the forecast.'}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('evidence/feed-recovery-20261213'))
    parser.add_argument('--install-profile', action='store_true', help='update the public profile used by health.py after successful verification')
    parser.add_argument('--resume', action='store_true', help='verify the previously pinned window without repeating a successful scan')
    args = parser.parse_args(); args.output.mkdir(parents=True, exist_ok=True)
    source = args.output/'receipt-sources'; source.mkdir(exist_ok=True)
    node = status(ONYX, 'onyx-1')
    end_height = max(int(path.name.split('-')[0]) for path in source.glob('*-block.json')) if args.resume else min(int(node['sync_info']['latest_block_height']), indexed('{latestBlockHeight}')['latestBlockHeight'])
    end = stamp(read_block(end_height, source)['result']['block']['header']['time'])
    if not args.resume and (datetime.now(timezone.utc)-end).total_seconds() > 120: raise ValueError('Indexer is too far behind to measure the current 48h')
    start = end-timedelta(hours=48); start_height = first_height(start, end_height, source)
    txs = json.loads((args.output/'feed-candidates.json').read_text()) if args.resume else list(candidates(start_height, end_height))
    (args.output/'feed-candidates.json').write_text(json.dumps(txs, indent=2)+'\n')
    with ThreadPoolExecutor(max_workers=1) as pool: receipts = list(pool.map(lambda tx: verify(tx, source), txs))
    profile = summarize(receipts, start, end, start_height, end_height)
    (args.output/'verified-feed-receipts.json').write_text(json.dumps(receipts, indent=2)+'\n')
    (args.output/'cost-profile.json').write_text(json.dumps(profile, indent=2)+'\n')
    (args.output/('cost-profile-'+str(end_height)+'.json')).write_text(json.dumps(profile, indent=2)+'\n')
    if args.install_profile: Path(__file__).with_name('cost_profile.json').write_text(json.dumps(profile, indent=2)+'\n')
    print(json.dumps(profile, indent=2))

if __name__ == '__main__': main()
