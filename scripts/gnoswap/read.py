#!/usr/bin/env python3
"""Read-only GnoSwap discovery with explicit chain checking and retained responses."""
import argparse,base64,json,time
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen

ONYX='https://gnoland-testnet-rpc.itrocket.net'
MAINNET='https://rpc.gno.land:443'
def fetch(url):
 with urlopen(Request(url,headers={'User-Agent':'Imara-GnoSwap-readonly/1.0'}),timeout=20) as response:return json.load(response)
def status(rpc,chain):
 raw=fetch(rpc+'/status');result=raw['result']
 if result['node_info']['network']!=chain or result['sync_info']['catching_up'] not in (False,'false'):raise RuntimeError('wrong chain or syncing')
 age=(datetime.now(timezone.utc)-datetime.fromisoformat(result['sync_info']['latest_block_time'].replace('Z','+00:00'))).total_seconds()
 if not -30<=age<=120:raise RuntimeError('stale RPC header')
 return result

def query(path,data='',rpc=ONYX):
 url=rpc+'/abci_query?'+urlencode({'path':json.dumps(path),'data':'0x'+data.encode().hex()})
 for attempt in range(3):
  try:
   raw=fetch(url)
   if raw.get('error'):raise RuntimeError(json.dumps(raw['error']))
   response=raw['result']['response'];base=response.get('ResponseBase',response)
   if base.get('Error') or base.get('error') or base.get('code'):raise RuntimeError(json.dumps(base))
   text=base64.b64decode(base.get('Data',base.get('data','')),validate=True).decode()
   return text,raw
  except OSError:
   if attempt==2:raise
   time.sleep(2**attempt)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('path');p.add_argument('data',nargs='?',default='');p.add_argument('--network',choices=['onyx','mainnet'],default='onyx');p.add_argument('--out',type=Path)
 a=p.parse_args();rpc=ONYX if a.network=='onyx' else MAINNET;chain='onyx-1' if a.network=='onyx' else 'gnoland-1'
 verified=status(rpc,chain);text,raw=query(a.path,a.data,rpc)
 if a.out:
  a.out.parent.mkdir(parents=True,exist_ok=True)
  a.out.with_suffix('.json').write_text(json.dumps({'at':datetime.now(timezone.utc).isoformat(),'rpc':rpc,'chain':chain,'height':verified['sync_info']['latest_block_height'],'path':a.path,'data':a.data,'response':raw},indent=2)+'\n')
  a.out.with_suffix('.txt').write_text(text)
 print(text)
if __name__=='__main__':main()
