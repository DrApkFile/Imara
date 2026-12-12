#!/usr/bin/env python3
"""Observe real Onyx oracle reads through Vercel until a continuous healthy hour is recorded."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ORIGIN = 'https://imara-omega.vercel.app'
PROTOCOL = 'gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/v2'

def oracle_value(text):
    match = re.fullmatch(r'\((\d+) uint64\)\s*\((true|false) bool\)\s*\(("(?:[^"\\]|\\.)*") string\)', text.strip())
    if not match:raise ValueError('invalid Imara OraclePrice response')
    return {'price_8_decimals':int(match[1]),'available':match[2]=='true','source':json.loads(match[3])}

def read(url):
    last = None
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers={'Cache-Control':'no-cache','User-Agent':'Imara-live-observer/1.0'}),timeout=15) as response:
                return json.load(response)
        except Exception as error:
            last = str(error)
            if attempt < 2:time.sleep(attempt+1)
    raise RuntimeError(last)

def probe():
    expression=PROTOCOL+'.OraclePrice()'
    query=ORIGIN+'/rpc/abci_query?'+urlencode({'path':json.dumps('vm/qeval'),'data':'0x'+expression.encode().hex()})
    with ThreadPoolExecutor(max_workers=2) as pool:
        status_job=pool.submit(read,ORIGIN+'/rpc/status')
        price_job=pool.submit(read,query)
        status=status_job.result()['result'];raw=price_job.result()['result']['response']
    body=raw.get('ResponseBase',raw)
    if body.get('Error') or body.get('error'):raise ValueError('OraclePrice chain query failed')
    value=oracle_value(base64.b64decode(body.get('Data') or body.get('data'),validate=True).decode())
    sync=status['sync_info'];height=int(sync['latest_block_height'])
    block_at=datetime.fromisoformat(sync['latest_block_time'].replace('Z','+00:00'))
    age=(datetime.now(timezone.utc)-block_at).total_seconds()
    healthy=(status['node_info']['network']=='onyx-1' and sync['catching_up'] in (False,'false') and
             height>0 and -30<=age<=120 and value['available'] and
             10000<=value['price_8_decimals']<=1000000000000 and value['source'].startswith('Clarion '))
    return {**value,'height':height,'block_at':block_at.isoformat(),'block_age_seconds':age,'healthy':healthy}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--seconds',type=int,default=3600)
    parser.add_argument('--max-minutes',type=int,default=150)
    parser.add_argument('--interval',type=int,default=60)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    start=time.monotonic();deadline=start+args.max_minutes*60;since=None;since_at=None;samples=[];resets=0;passed=False
    while time.monotonic()<deadline:
        tick=time.monotonic();record={'at':datetime.now(timezone.utc).isoformat(),'origin':ORIGIN,'real_reads':True}
        try:record.update(probe())
        except Exception as error:record.update(healthy=False,error=str(error))
        now=time.monotonic()
        if record['healthy']:
            if since is None:since=now;since_at=record['at']
        else:
            if since is not None:resets+=1
            since=None;since_at=None
        elapsed=0 if since is None else now-since
        record['continuous_healthy_seconds']=round(elapsed,3);samples.append(record)
        with (args.output/'samples.jsonl').open('a') as stream:stream.write(json.dumps(record)+'\n')
        print(json.dumps(record),flush=True)
        passed=elapsed>=args.seconds
        summary={'origin':ORIGIN,'required_healthy_seconds':args.seconds,'passed':passed,'healthy_since':since_at,
                 'continuous_healthy_seconds':round(elapsed,3),'samples':len(samples),'unhealthy_samples':sum(not r['healthy'] for r in samples),
                 'segment_resets':resets,'updated_at':datetime.now(timezone.utc).isoformat(),'total_elapsed_seconds':round(now-start,3)}
        (args.output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
        if passed:break
        time.sleep(max(0,args.interval-(time.monotonic()-tick)))
    return 0 if passed else 1

if __name__=='__main__':raise SystemExit(main())
