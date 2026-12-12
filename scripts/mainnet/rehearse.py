#!/usr/bin/env python3
"""Execute one approved Onyx rehearsal step, with private stdin and a durable no-retry intent."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/attester'))
import bot
OWNER = 'g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh'
RPC = 'https://rpc.onyx.testnets.gno.land:443'
BASE = f'gno.land/r/{OWNER}/imara/rehearsal'
PRIVATE = Path.home()/'.config/imara-rehearsal'
GNOKEY = str(Path.home()/'.gno/bin/gnokey')


def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('step',choices=['deploy-oracle','deploy-protocol','fund-1','fund-2','fund-3','open','sp','savings','withdraw','redeem'])
 args=parser.parse_args();step=args.step
 journal=PRIVATE/'rehearsal-intents';journal.mkdir(mode=0o700,exist_ok=True)
 pending=journal/(step+'.pending.json');confirmed=journal/(step+'.confirmed.json')
 if confirmed.exists() or pending.exists():raise RuntimeError(step+': already executed or requires reconciliation; refusing repeat')
 # Local v1.8.1 rehearsal: OpenTrove stores 10,165 bytes (1.0165 GNOT), so 1 GNOT is too low.
 send=0;fee=37500;deposit=2000000;gas=30000000
 environment=dict(os.environ,GNOROOT=str(Path.home()/'.gno/src'),GOMEMLIMIT='1GiB')
 environment['PATH']=str(Path.home()/'.gno/bin')+os.pathsep+environment.get('PATH','')
 if step.startswith('deploy-'):
  oracle=step=='deploy-oracle';fee=25000 if oracle else 250000;gas=20000000 if oracle else 200000000;deposit=2000000 if oracle else 20000000
  directory='gno/r/imara/rehearsal/'+('oracle' if oracle else 'protocol')
  command=['bash','scripts/deploy-onyx.sh',directory,'imara-dev']
  environment.update(IMARA_SPIKE_PASSWORD_STDIN='1',IMARA_ONYX_GAS_FEE_UGNOT=str(fee),IMARA_ONYX_GAS_WANTED=str(gas),IMARA_ONYX_MAX_DEPOSIT_UGNOT=str(deposit))
 elif step.startswith('fund-'):
  recipient=json.loads((PRIVATE/'attesters.json').read_text())[int(step[-1])-1]['address']
  send=250000;fee=2500;gas=2000000;deposit=0
  command=[GNOKEY,'maketx','send','-insecure-password-stdin','-to',recipient,'-send',str(send)+'ugnot',
           '-gas-wanted',str(gas),'-gas-fee',str(fee)+'ugnot','-chainid','onyx-1','-remote',RPC,'-broadcast','imara-dev']
 else:
  function,arguments={'open':('OpenTrove',['2000000']), 'sp':('DepositSP',['500000']),
   'savings':('DepositSavings',['500000']), 'withdraw':('WithdrawSavings',[]), 'redeem':('Redeem',['10000','100'])}[step]
  if step=='open':send=100000000
  if step=='withdraw':
   # Read-only qeval uses the rehearsal protocol, never the original Live/Demo realm.
   old=bot.REALM
   try:
    bot.REALM=BASE+'/protocol/v1'
    values=[int(value) for value in re.findall(r'\((\d+) (?:u?int64)\)', bot.rpc_query('SavingsSharesOf(address("'+OWNER+'"))'))]
   finally:bot.REALM=old
   if len(values)!=1 or values[0]<=0:raise RuntimeError('no positive savings shares to withdraw')
   arguments=[str(values[0])]
  if step=='open':
   old=bot.REALM
   try:
    bot.REALM=BASE+'/protocol/v1';price=bot.rpc_query('OraclePrice()')
   finally:bot.REALM=old
   values=[int(value) for value in re.findall(r'\((\d+) (?:u?int64)\)', price)]
   if '(true bool)' not in price or len(values)!=1 or values[0]<=0 or send*values[0]*10000 < 2510000*100000000*15000:
    raise RuntimeError('fresh price cannot validate 100 GNOT / 2 IMD at 150% MCR')
  command=[GNOKEY,'maketx','call','-insecure-password-stdin','-pkgpath',BASE+'/protocol/v1','-func',function]
  for argument in arguments:command+=['-args',argument]
  if send:command+=['-send',str(send)+'ugnot']
  command+=['-gas-wanted',str(gas),'-gas-fee',str(fee)+'ugnot','-max-deposit',str(deposit)+'ugnot',
            '-chainid','onyx-1','-remote',RPC,'-broadcast','imara-dev']
 status=bot.rpc_read('/status','rehearsal status')['result']
 if status['node_info']['network']!='onyx-1' or status['sync_info']['catching_up'] not in (False,'false'):raise RuntimeError('wrong chain or syncing')
 balance=bot.read_bank_balance(OWNER)
 if balance-send-fee-deposit < 100000000:raise RuntimeError('maximum rehearsal cost would breach imara-dev 100 GNOT reserve')
 record={'step':step,'at':datetime.now(timezone.utc).isoformat(),'chain':'onyx-1', 'command':shlex.join(command),
         'balance_before_ugnot':balance,'send_ugnot':send,'gas_fee_ugnot':fee,'gas_wanted':gas,'max_deposit_ugnot':deposit}
 print(json.dumps(record),flush=True)
 fd=os.open(pending,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'w') as stream:json.dump(record,stream)
 password=(Path.home()/'.config/imara-onyx/imara-dev.passphrase').read_text().strip()
 result=subprocess.run(command,input=password+'\n',text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                       env=environment,cwd=ROOT,timeout=600)
 output=result.stdout.replace(password,'[REDACTED]')
 print(output,flush=True)
 match=re.search(r'^TX HASH:[ \t]*([A-Za-z0-9+/]{43}=|[A-Fa-f0-9]{64})[ \t]*$',output,re.M)
 if result.returncode or 'OK!' not in output or not match:raise RuntimeError('not confirmed; preserve pending intent and reconcile before any retry')
 record.update(tx_hash=match[1],output=output,exit_code=result.returncode)
 with (ROOT/'evidence/mn1/receipts.jsonl').open('a') as stream:stream.write(json.dumps(record)+'\n')
 pending.rename(confirmed)
 return 0

if __name__=='__main__':
 try:raise SystemExit(main())
 except Exception as error:
  print(json.dumps({'event':'rehearsal_stopped','reason':str(error)}));raise SystemExit(1)
