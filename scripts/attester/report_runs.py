#!/usr/bin/env python3
"""Collect public workflow decisions and measured Onyx fees; no key or secret access."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess

REPO = 'DrApkFile/Imara'
EVENTS = {'trigger','gas_runway','provider_quote','sources','source_filter','market_consensus',
          'posting_decision','submission_intent','submit','round_decision','refused','oracle_result','rpc_read_failed'}


def collect(run_id, output):
    metadata = json.loads(subprocess.check_output(['gh','run','view',str(run_id),'--repo',REPO,
        '--json','databaseId,status,conclusion,createdAt,updatedAt,headSha,event,displayTitle'],text=True,timeout=30))
    if metadata['status'] != 'completed':
        return {**metadata,'pending':True}
    raw = subprocess.check_output(['gh','run','view',str(run_id),'--repo',REPO,'--log'],text=True,timeout=60)
    events = []
    for line in raw.splitlines():
        start = line.find('{"event":')
        if start < 0:continue
        try:value = json.loads(line[start:])
        except ValueError:continue
        if value.get('event') in EVENTS:events.append(value)
    submissions = []
    for event in events:
        if event['event'] != 'submit':continue
        text = event['output']
        def value(label):
            match = re.search(label+r':[ \t]*(\d+)',text)
            return int(match[1]) if match else None
        tx_hash = event.get('tx_hash')
        try:hex_hash = base64.b64decode(tx_hash,validate=True).hex() if tx_hash else None
        except ValueError:hex_hash = None
        submissions.append({'key':event['key'],'price_8_decimals':event['price_8_decimals'],
            'hash_base64':tx_hash,'hash_hex':hex_hash,'height':value('HEIGHT'),
            'gas_used':value('GAS USED'),'storage_fee_ugnot':value('STORAGE FEE'),
            'total_cost_ugnot':value('TOTAL TX COST'),'exit_code':event.get('exit_code')})
    intents = sum(event['event']=='submission_intent' for event in events)
    measured = len(submissions)==intents and all(item['total_cost_ugnot'] is not None for item in submissions)
    record = {**metadata,'events':events,'submissions':submissions,
              'confirmed_posts':sum(item['exit_code']==0 for item in submissions),
              'post_decisions':[event for event in events if event['event']=='posting_decision'],
              'total_measured_ugnot':sum(item['total_cost_ugnot'] for item in submissions) if measured else None,
              'no_submission_intent':not any(event['event']=='submission_intent' for event in events)}
    (output/(str(run_id)+'.json')).write_text(json.dumps(record,indent=2)+'\n')
    return {key:value for key,value in record.items() if key not in ('events','post_decisions')}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run_ids',type=int,nargs='+')
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    def read(run_id):
        try:return collect(run_id,args.output)
        except Exception as error:return {'databaseId':run_id,'collection_error':str(error)}
    with ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(read,args.run_ids))
    (args.output/'index.json').write_text(json.dumps(results,indent=2)+'\n')
    for result in results:print(json.dumps({key:value for key,value in result.items() if key!='submissions'}))
    return int(any('collection_error' in result for result in results))

if __name__=='__main__':raise SystemExit(main())
