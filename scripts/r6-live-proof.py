#!/usr/bin/env python3
"""Open and verify the authorized small live v2 position, preserving every read."""
import importlib.util, json
from pathlib import Path
spec=importlib.util.spec_from_file_location('proof',Path(__file__).with_name('prove-demo.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
m.DEMO='gno.land/r/'+m.DEPLOYER+'/imara/v2';m.PROOF_ROOT=m.ROOT/'evidence/r6/live-v2'
p=m.Proof('T01','balance-read-retry')
page=p.query('Render(":params")');m.check('DEMO' not in page and 'reserve micro-IMD: 500000' in page,'Wrong live parameters')
m.check(p.value('GetTrove("'+m.DEPLOYER+'").Debt')==0,'Already open; do not duplicate')
price=p.query('OraclePrice()');m.check('(true bool)' in price,'Fresh Clarion price required');fixed=m.integers(price)[0]
# Fixed public price here is the reviewed funding plan, never an oracle input.
m.check(fixed==3756539,'Price changed from displayed funding plan')
coll=(2510000*200000000+fixed-1)//fixed
r=p.call('01-open-live-v2','OpenTrove',2000000,send=coll)
m.check(p.value('GetTrove("'+m.DEPLOYER+'").Debt')==2510000,'Debt mismatch')
m.check(p.value('GetTrove("'+m.DEPLOYER+'").Collateral')==coll,'Collateral mismatch')
m.check(p.value('TotalSupply()')==2510000,'Supply mismatch')
bank,assigned,dust=m.integers(p.query('NativeCustody()'));m.check(bank==assigned==coll and dust==0,'Custody mismatch')
p.query('Render(":trove/'+m.DEPLOYER+'")');p.query('Totals()')
p.save('result',{'verified':True,'price_8_decimals':fixed,'collateral_ugnot':coll,'debt_micro_IMD':2510000,'borrow_micro_IMD':2000000,'fee_micro_IMD':10000,'reserve_micro_IMD':500000,'icr_bps':(coll*fixed//100000000)*10000//2510000,'transactions':p.txns,'observations':p.observations})
print(json.dumps({'verified':True,'hash':r['tx_hash'],'height':r['height'],'collateral':coll}))
