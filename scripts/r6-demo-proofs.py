#!/usr/bin/env python3
"""Resume the reconciled DEMO3 transaction, then run proofs serially."""
import importlib.util, json, base64, hashlib
from pathlib import Path
spec=importlib.util.spec_from_file_location('proof',Path(__file__).with_name('prove-demo.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
block=json.loads((m.ROOT/'evidence/r6/demo3-price-block.json').read_text())
results=json.loads((m.ROOT/'evidence/r6/demo3-price-block_results.json').read_text())
tx=base64.b64decode(block['result']['block']['data']['txs'][0])
m.check(b'SetDemoPrice' in tx and m.DEMO.encode() in tx,'Wrong reconciled transaction')
base=results['result']['results']['deliver_tx'][0]['ResponseBase']
m.check(base.get('Error') is None and any(e.get('type')=='demo_price' for e in base['Events']),'Reconciled price transaction failed')
p=m.Proof('T01','resumed')
record=json.loads((m.PROOF_ROOT/'T01/initial/01-demo-price.json').read_text())
record.update(tx_hash=base64.b64encode(hashlib.sha256(tx).digest()).decode(),height=1733482,verified=True,reconciled_from_block=True)
p.save('00-reconciled-price',record)
original=p.call
def resumed_call(label,function,*args,**options):
 if label=='01-demo-price':
  p.txns.append(record);return record
 return original(label,function,*args,**options)
p.call=resumed_call
p.guard();m.t01(p)
for acceptance in ['T02','T03','T04','stale-start']:
 proof=m.Proof(acceptance)
 proof.guard();m.STEPS[acceptance](proof)
