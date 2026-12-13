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
    return {'at': datetime.now(timezone.utc).isoformat(), 'network': 'onyx-1', 'read_only': True, 'instances': rows,
            'funding': funding_probe() if not status_error else {'state': 'UNVERIFIABLE', 'details': 'Funding RPC chain could not be verified', 'accounts': []}}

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
        print('Funding through ' + funding.get('cutoff_exclusive', '2026-12-22 00:00 UTC') + ' (measured costs + 20% reserve)')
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
    unknown = funding.get('state') == 'UNVERIFIABLE' or funding.get('cost_data_stale')
    short = any(row['state'] != 'FUNDED' for row in funding.get('accounts', []))
    return 2 if 'UNREACHABLE' in states or unknown else 1 if 'FROZEN' in states or short else 0

if __name__ == '__main__':
    raise SystemExit(main())
