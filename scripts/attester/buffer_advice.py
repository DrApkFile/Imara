"""Read-only Onyx dev-buffer advice. Never signs, transfers or counts future credits."""
from demo_local import ADDRESS
from bot import KEYS

FEE = 25000
OPERATING_RESERVE = 20_000_000

def advise(funding):
    rows = {row['address']:row for row in funding.get('accounts', [])}
    if not rows: return None
    source = rows.get(ADDRESS, {})
    result = {'address':ADDRESS, 'balance_ugnot':source.get('balance_ugnot'),
              'state':'UNVERIFIABLE', 'automatic_transfers':False,
              'announced_future_credits_counted':False}
    if funding.get('cost_data_stale'):
        return {**result,'details':'Refresh stale receipt costs before using top-up advice'}
    if source.get('balance_ugnot') is None or 'target_with_20_percent_buffer_ugnot' not in source:
        return {**result,'details':'Dev balance or protected Demo budget unavailable'}
    known = [rows.get(address, {}) for _, address in KEYS]
    if any(row.get('balance_ugnot') is None or 'shortfall_ugnot' not in row for row in known):
        return {**result,'details':'Read all three Live balances before prioritizing a transfer'}
    protected = source['target_with_20_percent_buffer_ugnot'] + OPERATING_RESERVE
    available = max(0, source['balance_ugnot']-protected)
    result.update(protected_demo_ugnot=source['target_with_20_percent_buffer_ugnot'],
                  operating_reserve_ugnot=OPERATING_RESERVE, protected_ugnot=protected,
                  available_ugnot=available, recommendations=[])
    needing = sorted((row for row in known if row['shortfall_ugnot']>0),
                     key=lambda row:(not row['would_run_out_before_cutoff'],row['projected_exhaustion_at']))
    remaining = available
    for row in needing:
        amount = ((row['shortfall_ugnot']+999999)//1000000)*1000000
        cost = amount+FEE
        index = next(n for n,(_,address) in enumerate(KEYS,1) if address==row['address'])
        result['recommendations'].append({'name':row['name'],'address':row['address'],
            'shortfall_ugnot':row['shortfall_ugnot'],'amount_ugnot':amount,'fee_ugnot':FEE,
            'max_storage_deposit_ugnot':0,
            'buffer_coverage':'COVERED' if remaining>=cost else 'MORE_BUFFER_NEEDED',
            'review_command':'python3 scripts/attester/topup.py '+str(index)+' --amount-ugnot '+str(amount)})
        remaining -= cost
    watch = min(known,key=lambda row:row['balance_ugnot']-row['target_with_20_percent_buffer_ugnot'])
    result.update(watch_next={'name':watch['name'],'address':watch['address'],
                             'headroom_ugnot':watch['balance_ugnot']-watch['target_with_20_percent_buffer_ugnot']},
                  additional_buffer_needed_ugnot=max(0,-remaining),
                  state='NO_TOPUP_NEEDED' if not needing else 'TOPUP_RECOMMENDED' if remaining>=0 else 'BUFFER_SHORTFALL')
    return result
