#!/usr/bin/env python3
"""One-shot Onyx payments deployment/proof; local key, durable intent, no broadcast retries."""
import argparse,fcntl,json,os,re,shlex,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/gnoswap'))
from read import query,status,ONYX
OWNER='g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh'
KIT=f'gno.land/p/{OWNER}/imara/payments/v1'
EXAMPLE=f'gno.land/r/{OWNER}/imara/tipjar/v1'
IMD=f'gno.land/r/{OWNER}/imara/v2'
PAYEE='g1d6v7k0djfqymspd8nvq7q3ccgf8zfj3zzdtpku'
OUT=ROOT/'evidence/payments'
STATE=Path.home()/'.local/state/imara/payments'
GNOKEY=str(Path.home()/'.gno/bin/gnokey')

def plan(step):
 gas,fee,deposit=20000000,25000,1000000
 if step.startswith('deploy-'):
  kit=step=='deploy-kit';realm=KIT if kit else EXAMPLE;directory='gno/p/imara/payments' if kit else 'gno/r/imara/tipjar'
  gas,fee,deposit=60000000,75000,5000000
  command=['bash','scripts/deploy-onyx.sh',directory,'imara-dev']
  expanded=[GNOKEY,'maketx','addpkg','-insecure-password-stdin','-pkgpath',realm,'-pkgdir',directory]
 else:
  # Plan is explicitly persisted and reviewed before --submit. Never invent an
  # expiry or select another user's request after the user reviewed a command.
  proof=json.loads((OUT/'proof-plan.json').read_text())
  if step=='request':realm=EXAMPLE;fn='CreateRequest';args=['100000','IMD payments kit proof',str(proof['expires_at']),PAYEE]
  elif step=='approve':realm=IMD;fn='Approve';args=[proof['merchant'],'100000']
  elif step=='checkout':realm=EXAMPLE;fn='Checkout';args=[str(proof['request_id'])]
  else:raise ValueError('unsupported step')
  command=[GNOKEY,'maketx','call','-insecure-password-stdin','-pkgpath',realm,'-func',fn]
  for argument in args:command+=['-args',argument]
  expanded=command
 flags=['-gas-wanted',str(gas),'-gas-fee',str(fee)+'ugnot','-max-deposit',str(deposit)+'ugnot','-simulate','test','-chainid','onyx-1','-remote','https://rpc.onyx.testnets.gno.land:443','-broadcast','imara-dev']
 expanded=expanded+flags
 if not step.startswith('deploy-'):command=expanded
 return command,expanded,gas,fee,deposit

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=['deploy-kit','deploy-example','request','approve','checkout']);p.add_argument('--submit',action='store_true');a=p.parse_args()
 command,expanded,gas,fee,deposit=plan(a.step)
 record={'at':datetime.now(timezone.utc).isoformat(),'step':a.step,'chain':'onyx-1','command':shlex.join(command),'expanded':shlex.join(expanded),'gas_wanted':gas,'gas_fee_ugnot':fee,'max_deposit_ugnot':deposit,'send_ugnot':0}
 print(json.dumps(record,indent=2),flush=True)
 if not a.submit:return
 if os.environ.get('GITHUB_ACTIONS')=='true':raise RuntimeError('imara-dev is local only')
 STATE.mkdir(mode=0o700,parents=True,exist_ok=True)
 with (STATE/'operations.lock').open('w') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  if list(STATE.glob('*.pending.json')):raise RuntimeError('pending intent; reconcile read-only before signing again')
  if (STATE/(a.step+'.confirmed.json')).exists():raise RuntimeError('step already confirmed')
  verified=status(ONYX,'onyx-1');record['before_height']=verified['sync_info']['latest_block_height']
  if a.step in ['deploy-example','request','approve','checkout']:
   required=[KIT] if a.step=='deploy-example' else [KIT,EXAMPLE]
   for package in required:
    meta=json.loads(query('vm/qpkgmeta_json',package)[0])
    allowed=['live','inert'] if a.step=='deploy-example' else ['live']
    if meta.get('status') not in allowed or meta.get('path')!=package:raise RuntimeError('dependency not ready: '+package)
    if a.step=='deploy-example' and meta.get('status')=='inert':
     policy=query('params/vm:p:code_submission_policy')[0]
     if policy.strip()!='"inert"':raise RuntimeError('cannot park dependent source outside inert policy')
  if not a.step.startswith('deploy-'):
   proof=json.loads((OUT/'proof-plan.json').read_text())
   if proof['expires_at']<=int(record['before_height']):raise RuntimeError('proof plan expired; prepare a fresh plan')
   merchant=query('vm/qeval',EXAMPLE+'.Merchant()')[0]
   expected_owner=query('vm/qeval',EXAMPLE+'.Owner()')[0]
   if merchant.strip()!='("'+proof['merchant']+'" address)' or expected_owner.strip()!='("'+OWNER+'" address)':raise RuntimeError('proof merchant or owner changed')
   if a.step in ['approve','checkout']:
    details=query('vm/qrender',EXAMPLE+':request/'+str(proof['request_id']))[0]
    required=['Status: **open**','(100000 micro-IMD)','Memo: IMD payments kit proof','Payee: `'+PAYEE+'`','Expires at block '+str(proof['expires_at'])+' (exclusive).']
    if not all(value in details for value in required):raise RuntimeError('stored request differs from the reviewed proof plan')
  if a.step.startswith('deploy-'):
   target=KIT if a.step=='deploy-kit' else EXAMPLE
   meta=json.loads(query('vm/qpkgmeta_json',target)[0])
   if meta.get('status')!='absent':raise RuntimeError('target path is not unused; do not overwrite')
  balance=int(re.fullmatch(r'"(\d+)ugnot"',query('bank/balances/'+OWNER)[0])[1])
  if balance-fee-deposit<100000000:raise RuntimeError('would breach the 100 native test GNOT reserve')
  record['balance_before_ugnot']=balance
  pending=STATE/(a.step+'.pending.json');pending.write_text(json.dumps(record,indent=2)+'\n');pending.chmod(0o600)
  password_file=Path.home()/'.config/imara-onyx/imara-dev.passphrase'
  if password_file.is_symlink() or password_file.stat().st_mode&0o077:raise RuntimeError('passphrase must be a private regular file')
  password=password_file.read_text().strip()
  env=dict(os.environ,PATH=str(Path.home()/'.gno/bin')+os.pathsep+os.environ['PATH'],GNOROOT=str(Path.home()/'.gno/src'),GOMEMLIMIT='1GiB',IMARA_SPIKE_PASSWORD_STDIN='1',IMARA_ONYX_GAS_FEE_UGNOT=str(fee),IMARA_ONYX_GAS_WANTED=str(gas),IMARA_ONYX_MAX_DEPOSIT_UGNOT=str(deposit))
  try:result=subprocess.run(command,input=password+'\n',text=True,capture_output=True,env=env,cwd=ROOT,timeout=600)
  except subprocess.TimeoutExpired:raise RuntimeError('uncertain broadcast outcome; intent retained; no automatic retry') from None
  output=(result.stdout+result.stderr).replace(password,'[REDACTED]');record.update(output=output,exit_code=result.returncode)
  for field,pattern in [('hash',r'(?m)^TX HASH:[ \t]*([A-Za-z0-9+/]{43}=|[A-Fa-f0-9]{64})[ \t]*$'),('height',r'HEIGHT:[ \t]*(\d+)'),('gas_used',r'GAS USED:[ \t]*(\d+)'),('storage_fee_ugnot',r'STORAGE FEE:[ \t]*(\d+)ugnot'),('storage_refund_ugnot',r'STORAGE REFUND:[ \t]*(\d+)ugnot')]:
   match=re.search(pattern,output);record[field]=match[1] if match else None
  (OUT/(a.step+'.json')).write_text(json.dumps(record,indent=2)+'\n');print(output,flush=True)
  if result.returncode or not record['hash'] or not record['height'] or 'OK!' not in output:raise RuntimeError('not confirmed; reconcile intent read-only before any new signing')
  pending.write_text(json.dumps(record,indent=2)+'\n');pending.rename(STATE/(a.step+'.confirmed.json'))
if __name__=='__main__':main()
