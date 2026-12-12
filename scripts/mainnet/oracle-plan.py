#!/usr/bin/env python3
"""Fetch real market quotes and plan mainnet posts; broadcasts are limited to an explicit Onyx rehearsal."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/attester'))
import bot
from posting import Sample, posting_plan
OWNER = 'g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh'
NETWORKS = {
 'mainnet': ('gnoland-1','https://rpc.gno.land:443',f'gno.land/r/{OWNER}/imara/oracle/v1'),
 'rehearsal': ('onyx-1','https://rpc.onyx.testnets.gno.land:443',f'gno.land/r/{OWNER}/imara/rehearsal/oracle/v1'),
}

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('network',choices=NETWORKS)
 parser.add_argument('--submit-rehearsal',action='store_true')
 parser.add_argument('--force-rehearsal-overwrite',action='store_true')
 args=parser.parse_args()
 if (args.submit_rehearsal or args.force_rehearsal_overwrite) and args.network!='rehearsal':
  parser.error('mainnet is read-only; request explicit approval for every command')
 chain,rpc,realm=NETWORKS[args.network]
 private=Path.home()/('.config/imara-'+args.network)
 keys=[(entry['name'],entry['address']) for entry in json.loads((private/'attesters.json').read_text())]
 def read(method,params={}):
  url=rpc+'/'+method+'?'+urlencode(params)
  with urlopen(Request(url,headers={'User-Agent':'Imara-oracle-planner/1.0','Cache-Control':'no-cache'}),timeout=15) as response:raw=json.load(response)
  if raw.get('error'):raise RuntimeError('RPC query failed')
  return raw['result']
 def query(expression):
  result=read('abci_query',{'path':json.dumps('vm/qeval'),'data':'0x'+(realm+'.'+expression).encode().hex()})['response']
  base=result.get('ResponseBase',result)
  if base.get('Error') or base.get('error'):raise RuntimeError('oracle read failed: '+expression)
  return base64.b64decode(base.get('Data') or base.get('data'),validate=True).decode()
 status=read('status')
 if status['node_info']['network']!=chain or status['sync_info']['catching_up'] not in (False,'false'):
  raise RuntimeError('wrong chain or syncing; no signing')
 with ThreadPoolExecutor(max_workers=3) as pool:texts=list(pool.map(lambda entry:query('GetAttestation(address("'+entry[1]+'"))'),keys))
 samples={}
 for (_,address),text in zip(keys,texts):
  match=re.fullmatch(r'\((\d+) int64\)\s*\((\d+) int64\)\s*\((true|false) bool\)',text.strip())
  if not match:raise RuntimeError('invalid oracle scalar response')
  if match[3]=='true':samples[address]=Sample(int(match[1]),int(match[2]),0)
 height=int(read('status')['sync_info']['latest_block_height'])
 started=time.monotonic();quotes,_,fixed=bot.collect()
 decisions=posting_plan(keys,fixed,height,samples)
 for decision in decisions.values():bot.emit('posting_decision',**decision)
 for name,address in keys:
  if decisions[name]['decision']=='skip' and not args.force_rehearsal_overwrite:continue
  command=[str(Path.home()/'.gno/bin/gnokey'),'maketx','call','-home',str(private/'keybase'),'-insecure-password-stdin',
   '-pkgpath',realm,'-func','Submit','-args','GNOT/USD','-args',str(fixed),'-gas-fee','25000ugnot',
   '-gas-wanted','20000000','-max-deposit','100000ugnot','-chainid',chain,'-remote',rpc,'-broadcast',name]
  bot.emit('oracle_command',network=args.network,command=shlex.join(command),gas_fee_ugnot=25000,max_deposit_ugnot=100000,broadcast=args.submit_rehearsal)
  if not args.submit_rehearsal:continue
  if chain!='onyx-1' or args.network!='rehearsal':raise RuntimeError('mainnet broadcast forbidden')
  if time.monotonic()-started>120:raise RuntimeError('quotes expired before broadcast')
  for quote in quotes:quote.check_fresh(time.time())
  intent=private/(name+'.pending.json')
  fd=os.open(intent,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  with os.fdopen(fd,'w') as stream:json.dump({'command':command,'at':datetime.now(timezone.utc).isoformat()},stream)
  password=(private/'attesters'/(name+'.passphrase')).read_text().strip()
  result=subprocess.run(command,input=password+'\n',text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120)
  output=result.stdout.replace(password,'[REDACTED]')
  bot.emit('rehearsal_submit',key=name,output=output)
  if result.returncode or 'OK!' not in output or 'TX HASH:' not in output:
   raise RuntimeError('submission not confirmed; inspect and reconcile pending intent, never retry blindly')
  intent.rename(private/(name+'.confirmed-'+str(time.time_ns())+'.json'))
 if args.submit_rehearsal:
  time.sleep(5)
  bot.emit('rehearsal_price',value=query('GetPrice("GNOT/USD")'))
 return 0

if __name__=='__main__':
 try:raise SystemExit(main())
 except Exception as error:
  print(json.dumps({'event':'refused','reason':type(error).__name__+': '+str(error)}));raise SystemExit(1)
