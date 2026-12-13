#!/usr/bin/env python3
"""Read-only verification of both original Onyx package submissions and source bytes."""
import base64,hashlib,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/gnoswap'))
from read import fetch,ONYX
from verify_onyx import fields,coin_amount
OUT=ROOT/'evidence/payments'

def check(name,record_name,directory):
 record=json.loads((OUT/record_name).read_text());height=record['height']
 block_path=OUT/(name+'-block.json');results_path=OUT/(name+'-results.json')
 block=json.loads(block_path.read_text()) if block_path.exists() else fetch(ONYX+'/block?height='+str(height))
 results=json.loads(results_path.read_text()) if results_path.exists() else fetch(ONYX+'/block_results?height='+str(height))
 block_path.write_text(json.dumps(block,indent=2)+'\n');results_path.write_text(json.dumps(results,indent=2)+'\n')
 header=block['result']['block']['header'];assert header['chain_id']=='onyx-1' and str(header['height'])==str(height)
 matches=[(index,base64.b64decode(tx)) for index,tx in enumerate(block['result']['block']['data']['txs'] or []) if base64.b64encode(hashlib.sha256(base64.b64decode(tx)).digest()).decode()==record['hash']]
 assert len(matches)==1
 index,raw=matches[0];tx=fields(raw);assert len(tx[1])==1
 msg=fields(tx[1][0]);assert msg[1]==[b'/vm.m_addpkg'];value=fields(msg[2][0]);package=fields(value[2][0]);path=package[2][0].decode()
 assert path==('gno.land/p/' if name=='kit' else 'gno.land/r/')+'g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/'+('payments/v1' if name=='kit' else 'tipjar/v1')
 assert value[1]==[b'g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh'] and value.get(3,[])==[] and value[4]==[b'5000000ugnot']
 fee=fields(tx[2][0]);assert fee[1]==[120000000] and fee[2]==[b'75000ugnot']
 digests={}
 for entry in package[3]:
  file=fields(entry);filename=file[1][0].decode();body=file.get(2,[b''])[0]
  source=(ROOT/directory/filename).read_bytes()
  if filename=='gnomod.toml':source=re.sub(rb'\n*\[\[replace\]\]\nold = "[^"\n]+"\nnew = "[^"\n]+"\n?',b'\n',source).rstrip(b'\n')+b'\n'
  assert source==body,(name,filename,'source differs from submitted bytes')
  digests[filename]=hashlib.sha256(body).hexdigest()
 result=results['result']['results']['deliver_tx'][index];base=result['ResponseBase'];assert not base.get('Error')
 assert int(result['GasUsed'])==int(record['gas_used']) and int(result['GasWanted'])==60000000
 storage=sum(coin_amount(event.get('fee_delta'))-coin_amount(event.get('fee_refund')) for event in base.get('Events') or [])
 return {'path':path,'hash':record['hash'],'hash_hex':hashlib.sha256(raw).hexdigest(),'height':int(height),'submitted_at':header['time'],'gas_used':int(result['GasUsed']),'gas_wanted':60000000,'gas_fee_ugnot':75000,'storage_at_submission_ugnot':storage,'max_deferred_deposit_ugnot':5000000,'source_SHA256':digests,'verified_success':True}

def main():
 receipts=[check('kit','deploy-kit.json','gno/p/imara/payments'),check('example','deploy-example-reconciled.json','gno/r/imara/tipjar')]
 report={'rpc':ONYX,'chain':'onyx-1','receipts':receipts,'gas_used':sum(r['gas_used'] for r in receipts),'gas_fees_ugnot':150000,'storage_charged_at_submission_ugnot':sum(r['storage_at_submission_ugnot'] for r in receipts),'max_total_deferred_deposit_ugnot':10000000,'note':'successful source submissions, not activation receipts; no duplicate/recovery broadcast'}
 (OUT/'verified-submissions.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
