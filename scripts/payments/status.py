#!/usr/bin/env python3
"""Read-only Onyx package status; optionally prepare, never submit, a 0.1 IMD proof."""
import argparse,importlib.util,json,re,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/gnoswap'))
from read import query,status,ONYX
spec=importlib.util.spec_from_file_location('imara_payments_operations',Path(__file__).with_name('onyx.py'))
operations=importlib.util.module_from_spec(spec);spec.loader.exec_module(operations)
KIT,EXAMPLE,OWNER,PAYEE=operations.KIT,operations.EXAMPLE,operations.OWNER,operations.PAYEE

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare-proof',action='store_true');a=p.parse_args()
 node=status(ONYX,'onyx-1');report={'at':datetime.now(timezone.utc).isoformat(),'rpc':ONYX,'height':node['sync_info']['latest_block_height'],'packages':[]}
 for path in [KIT,EXAMPLE]:
  metadata=json.loads(query('vm/qpkgmeta_json',path)[0]);report['packages'].append(metadata)
 print(json.dumps(report,indent=2),flush=True)
 if not a.prepare_proof:return
 if not all(meta.get('status')=='live' and meta.get('path')==path for meta,path in zip(report['packages'],[KIT,EXAMPLE])):raise RuntimeError('both packages must be active before preparing any payment')
 merchant=re.fullmatch(r'\("(g1[a-z0-9]+)" address\)\s*',query('vm/qeval',EXAMPLE+'.Merchant()')[0])
 owner=re.fullmatch(r'\("(g1[a-z0-9]+)" address\)\s*',query('vm/qeval',EXAMPLE+'.Owner()')[0])
 request_id=re.fullmatch(r'\((\d+) uint64\)\s*',query('vm/qeval',EXAMPLE+'.NextID()')[0])
 if not merchant or not owner or owner[1]!=OWNER or not request_id:raise RuntimeError('merchant, owner or request read invalid')
 plan={'at':report['at'],'chain':'onyx-1','merchant':merchant[1],'request_id':int(request_id[1]),'amount_micro_imd':100000,'payee':PAYEE,'expires_at':int(report['height'])+900}
 (ROOT/'evidence/payments/proof-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 print(json.dumps(plan,indent=2))
if __name__=='__main__':main()
