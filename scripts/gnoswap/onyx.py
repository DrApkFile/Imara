#!/usr/bin/env python3
"""Local-only approved Onyx pool operations, with durable intents and no broadcast retries."""
import argparse,base64,fcntl,json,os,re,shlex,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
from read import ONYX,query,status
ROOT=Path(__file__).resolve().parents[2]
OWNER='g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh'
IMD=f'gno.land/r/{OWNER}/imara/v2'
W='gno.land/r/gnoland/wugnot';G='gno.land/r/gnoswap/gns';POOL='gno.land/r/gnoswap/pool';ROUTER='gno.land/r/gnoswap/router';POSITION='gno.land/r/gnoswap/position'
ADDRESSES={POOL:'g1dexaf6aqkkyr9yfy9d5up69lsn7ra80af34g5v',ROUTER:'g1vc883gshu5z7ytk5cdynhc8c2dh67pdp4cszkp',POSITION:'g1y3uyaa63sjxvah2cx3c2usavwvx97kl8m2v7ye'}
STATE=Path.home()/'.local/state/imara/gnoswap'
OUT=ROOT/'evidence/gnoswap'
def command(step,plan):
 fn,args,realm,send,gas,deposit={
  'wrap':('Deposit',[],W,55000000,20000000,1000000),
  'approve-swap':('Approve',[ADDRESSES[ROUTER],'26000000'],W,0,20000000,1000000),
  'swap':('ExactOutSingleSwapRoute',[W+'.wugnot',G+'.GNS','100000000',W+'.wugnot:'+G+'.GNS:3000','26000000','0',str(plan.get('deadline',int(datetime.now(timezone.utc).timestamp())+900)),''],ROUTER,0,300000000,10000000),
  'approve-fee':('Approve',[ADDRESSES[POOL],'100000000'],G,0,20000000,1000000),
  'create':('CreatePool',[IMD+'.IMD',W+'.wugnot','3000',str(plan.get('sqrtPriceX96','UNPLANNED'))],POOL,0,300000000,10000000),
  'approve-imd':('Approve',[ADDRESSES[POOL],'1000000'],IMD,0,20000000,1000000),
  'approve-lp':('Approve',[ADDRESSES[POOL],'27000000'],W,0,20000000,1000000),
  'approve-pool-imd':('Approve',[ADDRESSES[POOL],'1000000'],IMD,0,20000000,1000000),
  'approve-pool-lp':('Approve',[ADDRESSES[POOL],'27000000'],W,0,20000000,1000000),
  'revoke-position-imd':('Approve',[ADDRESSES[POSITION],'0'],IMD,0,20000000,1000000),
  'revoke-position-lp':('Approve',[ADDRESSES[POSITION],'0'],W,0,20000000,1000000),
  'revoke-router':('Approve',[ADDRESSES[ROUTER],'0'],W,0,20000000,1000000),
  'revoke-pool-lp':('Approve',[ADDRESSES[POOL],'0'],W,0,20000000,1000000),
  'mint-final':('Mint',[IMD+'.IMD',W+'.wugnot','3000','-887220','887220','1000000','27000000','990000',str(plan.get('minWugnot','UNPLANNED')),str(plan.get('deadline',int(datetime.now(timezone.utc).timestamp())+900)),OWNER,''],POSITION,0,300000000,10000000),
 }[step]
 fee=gas//800
 cmd=[str(Path.home()/'.gno/bin/gnokey'),'maketx','call','-insecure-password-stdin','-pkgpath',realm,'-func',fn]
 for arg in args:cmd+=['-args',arg]
 if send:cmd+=['-send',str(send)+'ugnot']
 cmd+=['-gas-wanted',str(gas),'-gas-fee',str(fee)+'ugnot','-max-deposit',str(deposit)+'ugnot','-simulate','test','-chainid','onyx-1','-remote',ONYX,'-broadcast','imara-dev']
 return cmd,send,fee,deposit

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=['wrap','approve-swap','swap','approve-fee','create','approve-imd','approve-lp','approve-pool-imd','approve-pool-lp','revoke-position-imd','revoke-position-lp','revoke-router','revoke-pool-lp','mint-final']);p.add_argument('--submit',action='store_true');a=p.parse_args()
 plan_file=OUT/'pool-plan.json';plan=json.loads(plan_file.read_text()) if plan_file.exists() else {}
 cmd,send,fee,deposit=command(a.step,plan)
 record={'at':datetime.now(timezone.utc).isoformat(),'step':a.step,'command':shlex.join(cmd),'send_ugnot':send,'gas_fee_ugnot':fee,'max_deposit_ugnot':deposit,'chain':'onyx-1'}
 print(json.dumps(record,indent=2),flush=True)
 if not a.submit:return
 if os.environ.get('GITHUB_ACTIONS')=='true':raise RuntimeError('local key only; no CI signing')
 if 'UNPLANNED' in cmd:raise RuntimeError('missing pool plan')
 STATE.mkdir(parents=True,exist_ok=True,mode=0o700)
 with (STATE/'lock').open('w') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  if list(STATE.glob('*.pending.json')):raise RuntimeError('pending intent: reconcile read-only; no signing')
  if (STATE/(a.step+'.confirmed.json')).exists():raise RuntimeError('step already confirmed; refusing repeat')
  verified=status(ONYX,'onyx-1');record['before_height']=verified['sync_info']['latest_block_height']
  native,_=query('bank/balances/'+OWNER);balance=int(re.fullmatch(r'"(\d+)ugnot"',native)[1])
  if balance-send-fee-deposit<100000000:raise RuntimeError('would breach 100 GNOT native reserve')
  record['balance_before_ugnot']=balance
  pending=STATE/(a.step+'.pending.json');pending.write_text(json.dumps(record,indent=2)+'\n');pending.chmod(0o600)
  password=(Path.home()/'.config/imara-onyx/imara-dev.passphrase').read_text().strip()
  try:
   result=subprocess.run(cmd,input=password+'\n',text=True,capture_output=True,timeout=600,env=dict(os.environ,GNOROOT=str(Path.home()/'.gno/src')))
  except subprocess.TimeoutExpired:raise RuntimeError('uncertain outcome; intent retained; NEVER retry broadcast') from None
  output=(result.stdout+result.stderr).replace(password,'[REDACTED]')
  record.update(exit_code=result.returncode,output=output)
  for field,pattern in [('hash',r'(?m)^TX HASH:[ \t]*([A-Za-z0-9+/]{43}=|[A-Fa-f0-9]{64})[ \t]*$'),('height',r'HEIGHT:\s*(\d+)'),('gas_used',r'GAS USED:\s*(\d+)'),('storage_fee_ugnot',r'STORAGE FEE:\s*(\d+)ugnot'),('storage_refund_ugnot',r'STORAGE REFUND:\s*(\d+)ugnot'),('storage_bytes',r'STORAGE DELTA:\s*(-?\d+) bytes')]:
   match=re.search(pattern,output);record[field]=match[1] if match else None
  record['balance_after_ugnot']=int(re.fullmatch(r'"(\d+)ugnot"',query('bank/balances/'+OWNER)[0])[1])
  (OUT/(a.step+'.json')).write_text(json.dumps(record,indent=2)+'\n');print(output,flush=True)
  if result.returncode or 'OK!' not in output or not record['hash']:raise RuntimeError('not confirmed; pending intent retained; reconcile before any new signing')
  pending.write_text(json.dumps(record,indent=2)+'\n');pending.rename(STATE/(a.step+'.confirmed.json'))
if __name__=='__main__':main()
