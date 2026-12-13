"""Measured-cost Onyx feed runway. Public balances only; no signing or keys."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re

import bot
import schedule
from demo_local import ADDRESS, query
from receipts import ceildiv

ACCOUNTS = (*bot.KEYS, ('imara-dev', ADDRESS))
PROFILE = Path(__file__).with_name('cost_profile.json')

def forecast(profile, balances, now):
    if profile.get('version') != 1 or profile.get('network') != 'onyx-1':
        raise ValueError('Measured cost profile is missing or for another network')
    measured = datetime.fromisoformat(profile['measured_until'])
    if now.tzinfo is None or measured.tzinfo is None or measured > now + timedelta(seconds=30):
        raise ValueError('Invalid/future cost measurement timestamp')
    rows = {row['address']: row for row in profile['accounts']}
    if set(rows) != {address for _, address in ACCOUNTS}:
        raise ValueError('Measured cost profile has another attester set')
    seconds = max(0, int((schedule.PRIMARY_END-now).total_seconds()))
    result = []
    for name, address in ACCOUNTS:
        row = rows[address]; unit, daily = row['unit_budget_ugnot'], row['planned_daily_posts']
        if not isinstance(unit, int) or unit <= 0 or not isinstance(daily, int) or not 1 <= daily <= 216:
            raise ValueError('Invalid measured cost/rate for ' + name)
        balance = balances[address]
        if balance is None:
            result.append({'name': name, 'address': address, 'state': 'UNVERIFIABLE', 'balance_ugnot': None})
            continue
        if not isinstance(balance, int) or balance < 0: raise ValueError('Invalid balance for ' + name)
        posts = ceildiv(seconds*daily, 86400)
        base = posts*unit; target = ceildiv(base*120, 100)
        depleted = now + timedelta(seconds=(balance*86400)//(unit*daily))
        result.append({'name': name, 'address': address, 'balance_ugnot': balance,
                       'measured_cost_per_post_ugnot': unit, 'planned_daily_posts': daily,
                       'remaining_posts': posts, 'projected_cost_ugnot': base,
                       'target_with_20_percent_buffer_ugnot': target,
                       'shortfall_ugnot': max(0, target-balance),
                       'would_run_out_before_cutoff': balance < base,
                       'projected_exhaustion_at': depleted.isoformat(),
                       'state': 'SHORTFALL' if balance < base else 'LOW_RESERVE' if balance < target else 'FUNDED'})
    return {'at': now.isoformat(), 'cutoff_exclusive': schedule.PRIMARY_END.isoformat(),
            'measured_until': profile['measured_until'],
            'cost_data_stale': now-measured > timedelta(hours=48),
            'forecast': profile['forecast'], 'accounts': result}

def probe(profile_path=PROFILE, now=None):
    now = now or datetime.now(timezone.utc)
    try:
        profile = json.loads(profile_path.read_text())
        def balance(address):
            text = query('bank/balances/' + address)
            if text.strip() == '""': return address, 0
            match = re.fullmatch(r'"(\d+)ugnot"\s*', text)
            if not match: raise ValueError('Invalid bank balance: ' + address)
            return address, int(match[1])
        balances, errors = {}, {}
        with ThreadPoolExecutor(max_workers=4) as pool:
            jobs = {address: pool.submit(balance, address) for _, address in ACCOUNTS}
            for address, job in jobs.items():
                try: balances[address] = job.result()[1]
                except Exception as error:
                    balances[address] = None; errors[address] = str(error)
        result = forecast(profile, balances, now)
        if errors:
            result.update(state='UNVERIFIABLE', details='Some bank balances could not be read', balance_errors=errors)
            for row in result['accounts']:
                if row['address'] in errors: row['details'] = errors[row['address']]
        return result
    except Exception as error:
        return {'state': 'UNVERIFIABLE', 'details': 'Funding runway: ' + str(error), 'accounts': []}
