#!/usr/bin/env python3
"""Read-only wallet balance snapshot using public ABCI, without keybase locks."""
import argparse,base64,datetime,json,re
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
RPC='https://rpc.onyx.testnets.gno.land:443'
KEYS=[('imara-dev','g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh'),('imara-attester-1','g1ad2t233d3gqs063zq0l8ktuvz5yu3ccuz7kjdk'),('imara-attester-2','g10z3eszwh5f6plc36fs4qqadv9e98vxlyx7zgun'),('imara-attester-3','g1ykut7qhdk6v5jf8ze9rn6hp3v8qmdpll8xfz2p')]
def snapshot(label):
 out=Path(__file__).resolve().parent.parent/'evidence/r6'/('balances-'+label+'.json')
 if out.exists():raise RuntimeError('Snapshot exists; choose a fresh label')
 records={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'accounts':{}}
 for key,addr in KEYS:
  url=RPC+'/abci_query?'+urlencode({'path':json.dumps('bank/balances/'+addr)})
  with urlopen(url,timeout=30) as r:raw=json.load(r)
  data=raw['result']['response']['ResponseBase']
  if data.get('Error'):raise RuntimeError(data['Error'])
  decoded=base64.b64decode(data['Data']).decode()
  match=re.search(r'(\d+)ugnot',decoded)
  if not match and decoded.strip():raise RuntimeError('Unknown bank response')
  records['accounts'][key]={'address':addr,'balance_ugnot':int(match.group(1)) if match else 0,'decoded':decoded,'raw':raw}
 out.write_text(json.dumps(records,indent=2)+'\n')
 print(json.dumps({k:v['balance_ugnot'] for k,v in records['accounts'].items()},indent=2));return records
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('label');snapshot(p.parse_args().label)
