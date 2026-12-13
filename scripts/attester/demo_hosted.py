#!/usr/bin/env python3
"""Submit one pre-signed Demo call after durably recording its hosted intent."""
import argparse
import io
import json
import os
from pathlib import Path
import re
import subprocess
import zipfile

import demo_local as demo
import demo_queue as queue
import demo_schedule as schedule

ARTIFACT = 'imara-demo-intent'
REPO = 'DrApkFile/Imara'
SKIP_AGE_BLOCKS = 300

def api(path):
    result = subprocess.run(['gh', 'api', 'repos/'+REPO+'/'+path],
                            capture_output=True, timeout=40)
    if result.returncode: raise demo.Refused('Hosted intent history could not be read; no broadcast')
    return result.stdout

def latest_intent():
    listing = json.loads(api('actions/artifacts?name='+ARTIFACT+'&per_page=100'))
    rows = listing['artifacts']
    if not rows: return None
    latest = max(rows, key=lambda row: row['id'])
    if latest['name'] != ARTIFACT or latest.get('expired'):
        raise demo.Refused('Latest hosted intent is expired/unverifiable')
    packed = api('actions/artifacts/'+str(latest['id'])+'/zip')
    if len(packed) > 100000: raise demo.Refused('Oversized hosted intent')
    with zipfile.ZipFile(io.BytesIO(packed)) as archive:
        entries = archive.infolist()
        if len(entries) != 1 or entries[0].filename != 'intent.json' or entries[0].file_size > 10000:
            raise demo.Refused('Invalid hosted intent artifact')
        return json.loads(archive.read('intent.json'))

def guard_previous(intent, number, sequence):
    if intent is None: return
    if (intent.get('chain') != 'onyx-1' or intent.get('address') != demo.ADDRESS or
            intent.get('account_number') != number or not isinstance(intent.get('sequence'), int)):
        raise demo.Refused('Invalid prior hosted intent identity')
    if sequence <= intent['sequence']:
        raise demo.Refused('Previous hosted broadcast is unresolved at its nonce; never automatically retry it. Hash: '+intent['hash'])
    # Verified current Onyx auth state has consumed this nonce, so the old
    # signature cannot land again. This alone does not claim a Demo receipt.
    print(json.dumps({'event':'previous_demo_nonce_consumed', 'hash':intent['hash'],
                      'sequence':intent['sequence'], 'current_sequence':sequence}))

def prepare(args):
    schedule.require_window()
    record={};status=demo.chain_status(record)
    observed=demo.price();height=int(status['sync_info']['latest_block_height'])
    if observed['height'] > height: raise demo.Refused('Demo sample ahead of verified RPC height')
    args.workdir.mkdir(mode=0o700, parents=True, exist_ok=False)
    if observed['available'] and observed['dollar'] and height-observed['height'] < SKIP_AGE_BLOCKS:
        result={'event':'demo_decision', 'decision':'skip', 'age_blocks':height-observed['height'], 'cost_ugnot':0}
        demo.write_json(args.workdir/'result.json',result);print(json.dumps(result))
        return False
    number,sequence=queue.account()
    guard_previous(latest_intent(),number,sequence)
    manifest=json.loads(queue.MANIFEST.read_text())
    rows=queue.decode(manifest,os.environ)
    offset=sequence-manifest['start_sequence']
    if number != manifest['account_number'] or not 0 <= offset < len(rows):
        raise demo.Refused('Demo signed queue exhausted/wrong account; local replenishment required')
    document=args.workdir/'transaction.json';demo.write_json(document,rows[offset])
    proof=queue.verify_document(document,number,sequence,args.verifier)
    intent={'chain':'onyx-1','address':demo.ADDRESS,'account_number':number,
            'sequence':sequence,'hash':proof['hash_base64'],'before_height':height,
            'queue_sha256':manifest['sha256'],'run_id':os.environ.get('GITHUB_RUN_ID'),
            'remaining_signed_calls':len(rows)-offset}
    demo.write_json(args.workdir/'intent.json',intent)
    print(json.dumps({'event':'demo_prepared',**intent,'gas_wanted':20000000,
                      'gas_fee_ugnot':25000,'max_deposit_ugnot':10000,'send_ugnot':0}))
    return True

def broadcast(args):
    schedule.require_window()
    # This phase is reachable only after upload-artifact has succeeded.
    intent=json.loads((args.workdir/'intent.json').read_text())
    record={'event':'hosted_demo_result',**intent,'state':'uncertain'}
    demo.chain_status({});number,sequence=queue.account()
    if (number,sequence)!=(intent['account_number'],intent['sequence']):
        raise demo.Refused('Onyx nonce changed after intent upload; no broadcast in this run')
    document=args.workdir/'transaction.json'
    queue.validate_document(json.loads(document.read_text()))
    proof=queue.verify_document(document,number,sequence,args.verifier)
    if proof['hash_base64']!=intent['hash']: raise demo.Refused('Signed hash changed since durable intent')
    command=[args.gnokey,'broadcast','-remote',demo.selected_rpc(),str(document)]
    print(json.dumps({'event':'demo_broadcast_intent','command':command,'hash':intent['hash'],
                      'gas_wanted':20000000,'gas_fee_ugnot':25000,'max_deposit_ugnot':10000}),flush=True)
    schedule.require_window()
    try:
        result=subprocess.run(command,capture_output=True,text=True,timeout=90,env=demo.clean_environment())
        record.update(exit_code=result.returncode,output=result.stdout+result.stderr)
        match=re.search(r'TX HASH:\s*(\S+)',result.stdout)
        height=re.search(r'HEIGHT:\s*(\d+)',result.stdout)
        if result.returncode or 'OK!' not in result.stdout or not match or not height or match[1]!=intent['hash']:
            raise demo.Refused('Hosted broadcast outcome uncertain; intent retained; no retry')
        record['height']=int(height[1])
        record['price_after']=demo.confirmed_price(record['height'])
        record['state']='confirmed'
        print(json.dumps(record),flush=True)
    finally:
        demo.write_json(args.workdir/'result.json',record)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['prepare','broadcast'])
    parser.add_argument('--workdir',type=Path,required=True)
    parser.add_argument('--verifier',type=Path,required=True)
    parser.add_argument('--gnokey',required=True)
    args=parser.parse_args()
    if os.environ.get('GITHUB_ACTIONS')!='true': raise demo.Refused('Hosted submission requires GitHub intent storage')
    if args.phase=='prepare':
        ready=prepare(args)
        with open(os.environ['GITHUB_OUTPUT'],'a') as output: output.write('ready='+str(ready).lower()+'\n')
    else: broadcast(args)

if __name__=='__main__': main()
