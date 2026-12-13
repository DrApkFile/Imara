#!/usr/bin/env python3
"""Verify recorded Onyx transaction bytes, calls, gas and storage against real blocks."""
import base64,hashlib,json,re,shlex
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from read import ONYX,fetch,status
ROOT=Path(__file__).resolve().parents[2]/'evidence/gnoswap'
def fields(data):
 result={};offset=0
 def integer():
  nonlocal offset
  value=shift=0
  while True:
   byte=data[offset];offset+=1;value|=(byte&127)<<shift
   if byte<128:return value
   shift+=7
   if shift>70:raise ValueError('invalid protobuf varint')
 while offset<len(data):
  key=integer();number,wire=key>>3,key&7
  if wire==0:value=integer()
  elif wire==2:
   size=integer();value=data[offset:offset+size];offset+=size
   if len(value)!=size:raise ValueError('truncated protobuf field')
  else:raise ValueError('unsupported transaction protobuf field')
  result.setdefault(number,[]).append(value)
 return result

def coin_amount(value):
 if value in (None,''):return 0
 if isinstance(value,dict):
  if value.get('denom')!='ugnot':raise ValueError('unexpected storage denom')
  return int(value['amount'])
 match=re.fullmatch(r'(\d+)ugnot',value)
 if not match:raise ValueError('invalid storage amount')
 return int(match[1])

def verify(record):
 height=record['height'];step=record['step']
 block_file=ROOT/(step+'-block.json');result_file=ROOT/(step+'-results.json')
 block=json.loads(block_file.read_text()) if block_file.exists() else fetch(ONYX+'/block?height='+height)
 result=json.loads(result_file.read_text()) if result_file.exists() else fetch(ONYX+'/block_results?height='+height)
 for name,raw in [('block',block),('results',result)]:
  (ROOT/(step+'-'+name+'.json')).write_text(json.dumps(raw,indent=2)+'\n')
 header=block['result']['block']['header'];assert header['chain_id']=='onyx-1' and str(header['height'])==height
 txs=block['result']['block']['data']['txs'] or []
 matches=[(i,base64.b64decode(tx)) for i,tx in enumerate(txs) if base64.b64encode(hashlib.sha256(base64.b64decode(tx)).digest()).decode()==record['hash']]
 assert len(matches)==1,(step,'hash not found exactly once')
 index,rawtx=matches[0];tx=fields(rawtx);assert len(tx[1])==1
 message=fields(tx[1][0]);assert message[1]==[b'/vm.m_call']
 call=fields(message[2][0]);text=lambda n:[v.decode() for v in call.get(n,[])]
 cmd=shlex.split(record['command']);value=lambda flag:cmd[cmd.index(flag)+1] if flag in cmd else ''
 args=[cmd[i+1] for i,v in enumerate(cmd) if v=='-args']
 assert text(1)==['g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh']
 assert text(4)==[value('-pkgpath')] and text(5)==[value('-func')] and text(6)==args
 assert text(2)==([value('-send')] if value('-send') else [])
 assert text(3)==[value('-max-deposit')]
 fee=fields(tx[2][0]);assert fee[1]==[int(value('-gas-wanted'))*2] and fee[2]==[value('-gas-fee').encode()]
 executed=result['result']['results']['deliver_tx'][index];base=executed['ResponseBase']
 assert not base.get('Error') and int(executed['GasUsed'])==int(record['gas_used'])
 assert int(executed['GasWanted'])==int(value('-gas-wanted'))
 events=base.get('Events') or [];storage=sum(coin_amount(e.get('fee_delta'))-coin_amount(e.get('fee_refund')) for e in events)
 assert storage==int(record['storage_fee_ugnot'] or 0)-int(record.get('storage_refund_ugnot') or 0),(step,storage)
 return {'step':step,'hash':record['hash'],'hash_hex':hashlib.sha256(rawtx).hexdigest(),'height':int(height),'func':value('-func'),'realm':value('-pkgpath'),'args':args,'send':value('-send'),'gas_used':int(executed['GasUsed']),'gas_fee_ugnot':record['gas_fee_ugnot'],'storage_fee_ugnot':storage,'total_tx_cost_ugnot':record['gas_fee_ugnot']+storage,'success':True,'verified':'block transaction bytes + hash + deliver result + gas + storage events'}
def main():
 node=status(ONYX,'onyx-1');records=[]
 for path in ROOT.glob('*.json'):
  raw=json.loads(path.read_text())
  if isinstance(raw,dict) and raw.get('step') and raw.get('hash') and raw.get('exit_code')==0:records.append(raw)
 with ThreadPoolExecutor(max_workers=1) as pool:verified=list(pool.map(verify,sorted(records,key=lambda r:int(r['height']))))
 report={'rpc':ONYX,'chain':'onyx-1','verified_at_height':node['sync_info']['latest_block_height'],'transactions':verified,'gas_used':sum(r['gas_used'] for r in verified),'gas_fee_ugnot':sum(r['gas_fee_ugnot'] for r in verified),'storage_fee_ugnot':sum(r['storage_fee_ugnot'] for r in verified),'total_tx_cost_ugnot':sum(r['total_tx_cost_ugnot'] for r in verified)}
 (ROOT/'verified-transactions.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({k:v for k,v in report.items() if k!='transactions'},indent=2));print('Verified',len(verified),'transaction hashes, exact calls, gas and costs')
if __name__=='__main__':main()
