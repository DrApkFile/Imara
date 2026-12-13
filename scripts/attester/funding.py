#!/usr/bin/env python3
"""Read-only gas AND storage coverage to the approved cutoff; no signing."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

import bot
import schedule
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'gnoswap'))
from read import query, status, ONYX

def opportunities(start, stop, minutes):
    first, end = int(start.timestamp()), int(stop.timestamp())
    return sum(max(0, -(-(end - minute * 60) // 3600) - -(-(first - minute * 60) // 3600)) for minute in minutes)

def projection(balances, now):
    remote = opportunities(now, schedule.PRIMARY_END, schedule.CLOUDFLARE_MINUTES + schedule.GITHUB_MINUTES)
    all_slots = opportunities(now, schedule.PRIMARY_END, schedule.TRIGGER_MINUTES)
    rows = []
    for name, address in bot.KEYS:
        balance = balances[address]
        if not isinstance(balance, int) or balance < 0: raise ValueError('invalid balance')
        cap = bot.SUBMISSION_FEE + bot.STORAGE_ALLOWANCE
        rows.append({'name': name, 'address': address, 'balance_ugnot': balance,
                     'gas_only_remaining_ugnot': all_slots * bot.SUBMISSION_FEE,
                     'remote_only_max_remaining_ugnot': remote * cap,
                     'all_triggers_max_remaining_ugnot': all_slots * cap,
                     'shortfall_ugnot': max(0, all_slots * cap - balance),
                     'covers_gas_only': balance >= all_slots * bot.SUBMISSION_FEE,
                     'covers_gas_and_storage_ceiling': balance >= all_slots * cap})
    return {'at': now.isoformat(), 'cutoff_exclusive': schedule.PRIMARY_END.isoformat(),
            'remote_slots_per_key': remote, 'all_slots_per_key': all_slots,
            'max_daily_gas_and_storage_per_key_ugnot': schedule.RUNS_PER_DAY * (bot.SUBMISSION_FEE + bot.STORAGE_ALLOWANCE),
            'note': 'Ceilings assume every scheduled opportunity posts. Skips cost zero; source outages and delayed jobs are not uptime guarantees. No transfers made.',
            'attesters': rows}

def main():
    node = status(ONYX, 'onyx-1')
    def balance(address):
        text = query('bank/balances/' + address)[0]
        match = re.fullmatch(r'"(\d+)ugnot"\s*', text)
        if not match: raise RuntimeError('balance unavailable: ' + address)
        return address, int(match[1])
    with ThreadPoolExecutor(max_workers=3) as pool:
        balances = dict(pool.map(balance, [address for _, address in bot.KEYS]))
    report = projection(balances, datetime.now(timezone.utc))
    report.update(chain='onyx-1', rpc=ONYX, height=node['sync_info']['latest_block_height'])
    print(json.dumps(report, indent=2))

if __name__ == '__main__': main()
