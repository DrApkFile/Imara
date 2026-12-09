#!/usr/bin/env python3
"""Execute the already displayed final plan once, recording every signed send."""
import importlib.util,json
from pathlib import Path
root=Path(__file__).resolve().parent.parent

def module(name,file):
 s=importlib.util.spec_from_file_location(name,root/'scripts'/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
ops=module('ops','r6-ops.py');balances=module('balances','r6-balances.py')
plan=json.loads((root/'evidence/r6/final-funding-plan.json').read_text())
if not json.loads((root/'evidence/r6/demo3/T05/initial/result.json').read_text())['verified']:raise RuntimeError('T05 incomplete')
current=balances.snapshot('funding-execution-start')
expected=plan['before'].copy()
if {k:v['balance_ugnot'] for k,v in current['accounts'].items()} != expected:raise RuntimeError('Balances changed; replan before sending')
for i,step in enumerate(plan['transfers'],1):
 command=['gnokey','maketx','send','-insecure-password-stdin','-to',step['address'],'-send',str(step['amount_ugnot'])+'ugnot','-gas-fee',str(step['fee_ugnot'])+'ugnot','-gas-wanted',str(step['gas_wanted']),'-chainid','onyx-1','-remote','https://rpc.onyx.testnets.gno.land:443','-broadcast',step['from']]
 record=ops.run('final-funding-'+str(i),command,key=step['from'],timeout=180)
 if not record['tx_hash'] or 'OK!' not in record['output']:raise RuntimeError('Unknown send outcome; reconcile before retrying')
 expected[step['from']]-=step['amount_ugnot']+step['fee_ugnot'];expected[step['to']]+=step['amount_ugnot']
 actual=balances.snapshot('after-final-funding-'+str(i))
 if {k:v['balance_ugnot'] for k,v in actual['accounts'].items()} != expected:raise RuntimeError('Unexpected bank balance; reconcile before next send')
if expected!=plan['projected'] or expected['imara-dev']!=20000000:raise RuntimeError('Final funding mismatch')
print('VERIFIED: dev20GNOT; attesters43.898718GNOT each before final price-refresh fees.',flush=True)
