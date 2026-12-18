#!/usr/bin/env python3
"""Read-only Onyx Live/Demo freshness. No key files, signing or transactions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import re

from demo_local import REALM as DEMO, query, rpc_read
from monitor_live import oracle_value
from posting import parse_submissions
from cutoff_budget import probe as funding_probe
import demo_queue
from buffer_advice import advise as buffer_advice
from schedule import hosted_rounds, PRIMARY_END

def queue_runway(funding, now=None):
    demo = next((row for row in funding.get('accounts', []) if row.get('address') == demo_queue.demo.ADDRESS), None)
    if not demo_queue.MANIFEST.exists() or demo is None:
        return None
    try:
        manifest = json.loads(demo_queue.MANIFEST.read_text())
        demo_queue.validate_manifest(manifest)
        number, sequence = demo_queue.account()
        if number != manifest['account_number'] or sequence < manifest['start_sequence']:
            raise ValueError('Onyx account/sequence does not match the Demo queue')
        remaining = max(0, manifest['start_sequence']+manifest['count']-sequence)
        if now is None:
            now = datetime.fromisoformat(funding['at']) if funding.get('at') else datetime.now(timezone.utc)
        # The pre-signed Demo queue ends on Demo's own date, not the market feed's.
        opportunities = hosted_rounds(now, demo_queue.schedule.PRIMARY_END)
        required = (opportunities*120+99)//100
        return {'state':'AVAILABLE' if remaining >= required else 'LOW_CAPACITY',
                'remaining_signed_calls':remaining,'required_with_20_percent_reserve':required,
                'hosted_trigger_opportunities':opportunities,
                'expected_paid_posts':demo.get('remaining_posts'),
                'forecast_with_20_percent_reserve':(demo['remaining_posts']*120+99)//100 if 'remaining_posts' in demo else None,
                'account_number':number,'current_sequence':sequence,
                'first_covered_sequence':manifest['start_sequence'],
                'last_covered_sequence':manifest['start_sequence']+manifest['count']-1,
                'signature_expires_at':None,'hosted_cutoff_exclusive':PRIMARY_END.isoformat(),
                'incoming_gnot_consumes_sequence':False,'outgoing_onyx_consumes_sequence':True,
                'wallet_key_in_ci':False}
    except Exception as error:
        return {'state':'UNVERIFIABLE','details':str(error)}

LIVE = DEMO.rsplit('/', 1)[0] + '/v2'
CLARION = 'gno.land/r/g1sp8hfpueqz79vydmjya3kzk5rx7pen2pu5nwt0/clarion/oracle/v3'
READS = {
    'live_price': LIVE + '.OraclePrice()',
    'live_params': CLARION + '.GetParams()',
    'live_samples': CLARION + '.GetSubmissions("GNOT/USD")',
    'demo_price': DEMO + '.OraclePrice()',
    'demo_height': DEMO + '.demoHeight',
    'demo_window': DEMO + '.DemoPriceMaxAgeBlocks',
}

def gnot(value):
    return str(value // 1000000) + "." + str(value % 1000000).zfill(6)

def integers(text):
    return [int(value) for value in re.findall(r'\((-?\d+) (?:u?int64|int)\)', text)]

def summarize(name, values, height):
    price = oracle_value(values[name.lower() + '_price'])
    if name == 'Live':
        params = integers(values['live_params'])
        if len(params) < 2 or not 1 <= params[1] <= 128:
            raise ValueError('invalid Clarion parameters')
        window, required = params[0], max(3, params[1])
        samples = parse_submissions(values['live_samples'])
        heights = [sample.height for sample in samples.values()]
    else:
        window_values = integers(values['demo_window'])
        sample_values = integers(values['demo_height'])
        if len(window_values) != 1 or len(sample_values) != 1 or sample_values[0] < 0:
            raise ValueError('invalid Demo stored height/freshness window')
        window, required = window_values[0], 1
        heights = sample_values if sample_values[0] else []
    if window <= 0 or any(at > height for at in heights):
        raise ValueError('invalid freshness window or sample ahead of observed RPC height')
    ages = sorted(height - at for at in heights)
    fresh = sum(age <= window for age in ages)
    available = price['available'] and fresh >= required and 10000 <= price['price_8_decimals'] <= 1000000000000
    return {**price, 'available': available, 'instance': name, 'state': 'AVAILABLE' if available else 'FROZEN',
            'height': height, 'youngest_age_blocks': ages[0] if ages else None,
            'oldest_age_blocks': ages[-1] if ages else None, 'fresh': fresh,
            'required': required, 'sample_kind': 'attesters' if name == 'Live' else 'DemoFeed post',
            'window_blocks': window}

def probe():
    values, failures = {}, {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {name: pool.submit(query, 'vm/qeval', expression) for name, expression in READS.items()}
        for name, job in jobs.items():
            try:
                values[name] = job.result()
            except Exception as error:
                failures[name] = str(error)
    height, status_error = None, None
    try:
        # Observe height after the samples, so a newly posted sample is not
        # compared with the earlier block that preceded it.
        status = rpc_read('/status', 'health Onyx status')['result']
        sync = status['sync_info']
        if status['node_info']['network'] != 'onyx-1' or not (sync['catching_up'] is False or sync['catching_up'] == 'false'):
            raise ValueError('RPC is not synced onyx-1')
        height = int(sync['latest_block_height'])
        at = datetime.fromisoformat(sync['latest_block_time'].replace('Z', '+00:00'))
        if height <= 0 or not -30 <= (datetime.now(timezone.utc) - at).total_seconds() <= 120:
            raise ValueError('RPC block header is stale or invalid')
    except Exception as error:
        status_error = str(error)
    rows = []
    for name in ('Live', 'Demo'):
        errors = {key: reason for key, reason in failures.items() if key.startswith(name.lower() + '_')}
        try:
            if status_error or errors:
                raise ValueError(status_error or '; '.join(key + ': ' + reason for key, reason in errors.items()))
            rows.append(summarize(name, values, height))
        except Exception as error:
            rows.append({'instance': name, 'state': 'UNREACHABLE', 'height': height, 'details': str(error)})
    funding = funding_probe() if not status_error else {'state': 'UNVERIFIABLE', 'details': 'Funding RPC chain could not be verified', 'accounts': []}
    return {'at': datetime.now(timezone.utc).isoformat(), 'network': 'onyx-1', 'read_only': True, 'instances': rows,
            'funding': funding, 'demo_hosted_queue':queue_runway(funding),
            'dev_buffer':buffer_advice(funding)}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    report = probe()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print('Onyx testnet freshness — ' + report['at'] + ' — read only')
        for row in report['instances']:
            if row['state'] == 'UNREACHABLE':
                print(row['instance'] + ': UNREACHABLE — ' + row['details'])
                continue
            youngest, oldest = row['youngest_age_blocks'], row['oldest_age_blocks']
            age = '— (unset)' if youngest is None else str(youngest) if youngest == oldest else f'{youngest}–{oldest}'
            print(f"{row['instance']}: {row['state']} | age {age} blocks | fresh {row['sample_kind']} "
                  f"{row['fresh']}/{row['required']} | window {row['window_blocks']} | block {row['height']}")
    funding = report.get('funding', {})
    if not args.json and funding:
        print('Funding through ' + funding.get('cutoff_exclusive', '2026-12-26 00:00 UTC') + ' (measured costs + 20% reserve)')
        if funding.get('state') == 'UNVERIFIABLE': print('FUNDING UNVERIFIABLE: ' + funding['details'])
        if funding.get('cost_data_stale'): print('FUNDING COST DATA STALE: refresh receipts.py before relying on this forecast')
        for row in funding.get('accounts', []):
            if row['state'] == 'UNVERIFIABLE':
                print(row['name'] + ': FUNDING UNVERIFIABLE — ' + row.get('details', 'balance unavailable'))
                continue
            print(f"{row['name']}: {row['state']} | balance {gnot(row['balance_ugnot'])} GNOT | "
                  f"shortfall {gnot(row['shortfall_ugnot'])} GNOT | "
                  f"projected exhaustion {row['projected_exhaustion_at']}")
    states = [row['state'] for row in report['instances']]
    buffer = report.get('dev_buffer') or {}
    if not args.json and buffer:
        balance = buffer.get('balance_ugnot')
        print('Dev buffer '+buffer['address']+': '+('—' if balance is None else gnot(balance))+' GNOT | '+buffer['state'])
        if buffer['state'] == 'UNVERIFIABLE':
            print('BUFFER ADVICE UNVERIFIABLE: '+buffer['details'])
        else:
            print('Protected Demo budget + operating reserve: '+gnot(buffer['protected_ugnot'])+
                  ' GNOT | available before transfer fees: '+gnot(buffer['available_ugnot'])+' GNOT')
            if not buffer['recommendations']:
                print('No Live top-up needed. Least reserve headroom: '+buffer['watch_next']['name']+
                      ' ('+gnot(buffer['watch_next']['headroom_ugnot'])+' GNOT).')
            for row in buffer['recommendations']:
                print('TOP UP '+row['name']+' '+row['address']+': '+gnot(row['amount_ugnot'])+
                      ' GNOT + '+gnot(row['fee_ugnot'])+' GNOT gas | '+row['buffer_coverage'])
                print('Review only: '+row['review_command'])
    queue = report.get('demo_hosted_queue') or {}
    if not args.json and queue:
        print('Hosted Demo signed-call capacity: '+json.dumps(queue))
    unknown = (funding.get('state') == 'UNVERIFIABLE' or funding.get('cost_data_stale') or
               queue.get('state') == 'UNVERIFIABLE' or buffer.get('state') == 'UNVERIFIABLE')
    short = any(row['state'] != 'FUNDED' for row in funding.get('accounts', [])) or queue.get('state') == 'LOW_CAPACITY'
    return 2 if 'UNREACHABLE' in states or unknown else 1 if 'FROZEN' in states or short else 0

if __name__ == '__main__':
    raise SystemExit(main())
