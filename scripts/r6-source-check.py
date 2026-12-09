#!/usr/bin/env python3
"""Verify immutable deployed non-test sources byte-for-byte through ABCI qfile."""
import base64,concurrent.futures,datetime,hashlib,json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
root=Path(__file__).resolve().parent.parent
out=root/'evidence/r6/deployed-source-check.json'
if out.exists():raise RuntimeError('Source-check evidence already exists')
def verify(item):
 instance,file=item
 realm='gno.land/r/g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh/imara/'+instance
 url='https://rpc.onyx.testnets.gno.land:443/abci_query?'+urlencode({'path':json.dumps('vm/qfile'),'data':'0x'+(realm+'/'+file.name).encode().hex()})
 with urlopen(url,timeout=40) as r:raw=json.load(r)
 base=raw['result']['response']['ResponseBase']
 if base.get('Error'):raise RuntimeError(base['Error'])
 source=base64.b64decode(base['Data'])
 expected=file.read_bytes()
 return {'realm':realm,'file':file.name,'match':source==expected,'local_sha256':hashlib.sha256(expected).hexdigest(),'deployed_sha256':hashlib.sha256(source).hexdigest()}
items=[(i,p) for i in ['v2','demo3'] for p in sorted((root/'gno/r/imara'/i).glob('*.gno')) if not p.name.endswith('_test.gno')]
records=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 for f in pool.map(verify,items):records.append(f)
verified=all(r['match'] for r in records)
out.write_text(json.dumps({'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'verified':verified,'files':records},indent=2)+'\n')
print(json.dumps({'verified':verified,'files':len(records)}))
if not verified:raise SystemExit(1)
