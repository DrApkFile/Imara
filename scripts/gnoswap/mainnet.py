#!/usr/bin/env python3
"""Optional mainnet pool plan. No signing without one explicit terminal yes per command."""
import argparse,base64,fcntl,hashlib,json,os,re,shlex,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
from read import MAINNET,query,status,fetch
from plan import opening_price
OWNER='g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh'
IMD=f'gno.land/r/{OWNER}/imara/v2';W='gno.land/r/gnoland/wugnot';G='gno.land/r/gnoswap/gns'
POOL='gno.land/r/gnoswap/pool';ROUTER='gno.land/r/gnoswap/router';POSITION='gno.land/r/gnoswap/position'
POOL_ADDR='g1dexaf6aqkkyr9yfy9d5up69lsn7ra80af34g5v';ROUTER_ADDR='g1vc883gshu5z7ytk5cdynhc8c2dh67pdp4cszkp'
STEPS=['wrap','approve-swap','swap','approve-fee','create','approve-imd','approve-lp','mint','clear-router','clear-lp']
STATE=Path.home()/'.local/state/imara/gnoswap-mainnet'
def integer(text):
 match=re.fullmatch(r'\((\d+) (?:u?int64)\)\s*',text)
 if not match:raise RuntimeError('expected one chain integer, no error')
 return int(match[1])
def quote_pair(text):
 match=re.fullmatch(r'\("(\d+)" string\)\s*\("(\d+)" string\)\s*\(undefined\)\s*',text)
 if not match:raise RuntimeError('mainnet GNS quote refused or returned an error')
 return int(match[1]),int(match[2])
def build_command(step,plan,gnokey):
 deadline=str(plan['deadline']);gns_fee=str(plan['gns_fee']);gns_buy=str(plan.get('gns_buy',plan['gns_fee']));swap_max=str(plan['swap_max']);lp_max=str(plan['lp_max'])
 configs={
 'wrap':(W,'Deposit',[],plan['wrap'],20000000,300000),
 'approve-swap':(W,'Approve',[ROUTER_ADDR,swap_max],0,20000000,300000),
 'swap':(ROUTER,'ExactOutSingleSwapRoute',[W+'.wugnot',G+'.GNS',gns_buy,W+'.wugnot:'+G+'.GNS:3000',swap_max,'0',deadline,''],0,300000000,700000),
 'approve-fee':(G,'Approve',[POOL_ADDR,gns_fee],0,20000000,300000),
 'create':(POOL,'CreatePool',[IMD+'.IMD',W+'.wugnot','3000',plan['sqrtPriceX96']],0,300000000,1600000),
 'approve-imd':(IMD,'Approve',[POOL_ADDR,'1000000'],0,20000000,300000),
 'approve-lp':(W,'Approve',[POOL_ADDR,lp_max],0,20000000,300000),
 'mint':(POSITION,'Mint',[IMD+'.IMD',W+'.wugnot','3000','-887220','887220','1000000',lp_max,'990000',str(plan['minWugnot']),deadline,OWNER,''],0,300000000,2500000),
 'clear-router':(W,'Approve',[ROUTER_ADDR,'0'],0,20000000,10000),
 'clear-lp':(W,'Approve',[POOL_ADDR,'0'],0,20000000,10000),
 }
 realm,fn,args,send,gas,deposit=configs[step];fee=gas//800
 command=[gnokey,'maketx','call','-pkgpath',realm,'-func',fn]
 for arg in args:command+=['-args',arg]
 if send:command+=['-send',str(send)+'ugnot']
 command+=['-gas-wanted',str(gas),'-gas-fee',str(fee)+'ugnot','-max-deposit',str(deposit)+'ugnot','-simulate','test','-chainid','gnoland-1','-remote',MAINNET,'-broadcast','imara-dev']
 return command,{'send_ugnot':send,'gas_wanted':gas,'gas_fee_ugnot':fee,'max_deposit_ugnot':deposit}
def confirmation(tty, reader=None):
 tty.write('MAINNET real money. Type exactly yes to authorize ONLY this command: ');tty.flush()
 return (reader or tty).readline().rstrip('\n')=='yes'
def read_plan():
 node=status(MAINNET,'gnoland-1')
 fee=integer(query('vm/qeval',POOL+'.GetPoolCreationFee()',MAINNET)[0])
 if fee<=0:raise RuntimeError('creation fee changed to zero; review plan explicitly')
 route=W+'.wugnot:'+G+'.GNS:3000'
 held=integer(query('vm/qeval',G+'.BalanceOf(address("'+OWNER+'"))',MAINNET)[0])
 buy=max(0,fee-held)
 amount_in,amount_out=quote_pair(query('vm/qeval',ROUTER+'.DrySwapRoute('+','.join(json.dumps(v) for v in [W+'.wugnot',G+'.GNS',str(buy),'EXACT_OUT',route,'100','10000000000'])+')',MAINNET)[0]) if buy else (0,0)
 if amount_out!=buy or (buy and amount_in<=0):raise RuntimeError('quote does not cover creation fee')
 sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'attester'));import bot
 quotes,median,fixed=bot.collect();plan=opening_price(fixed)
 plan.update(gns_fee=fee,gns_buy=buy,swap_quote=amount_in,swap_max=(amount_in*102+99)//100,lp_max=27000000,deadline=int(time.time())+900,
             review_by=min(int(time.time())+120,min(int(q.updated_at)+300 for q in quotes)),at=datetime.now(timezone.utc).isoformat(),market_median=str(median),height=node['sync_info']['latest_block_height'])
 wrapped=integer(query('vm/qeval',W+'.BalanceOf(address("'+OWNER+'"))',MAINNET)[0])
 plan['wrap']=max(0,plan['swap_max']+plan['lp_max']-wrapped)
 return plan

def preflight(step,plan):
 status(MAINNET,'gnoland-1')
 for realm in [IMD,W,G,POOL,POSITION,ROUTER]:
  meta=json.loads(query('vm/qpkgmeta_json',realm,MAINNET)[0])
  if meta.get('path')!=realm or meta.get('status')!='live':raise RuntimeError('mainnet package is not active: '+realm)
 registry=query('vm/qrender','gno.land/r/nt/grc20reg/v0:'+IMD+'.IMD',MAINNET)[0]
 if 'Imara Dollar' not in registry or 'decimals: 6' not in registry:raise RuntimeError('mainnet IMD registration not verified')
 if integer(query('vm/qeval',POOL+'.GetPoolCreationFee()',MAINNET)[0])!=plan['gns_fee']:raise RuntimeError('fee changed; plan again')
 pool=IMD+'.IMD:'+W+'.wugnot:3000'
 if step=='create':
  exists=query('vm/qeval',POOL+'.ExistsPoolPath('+json.dumps(pool)+')',MAINNET)[0]
  if exists.strip()!='(false bool)':raise RuntimeError('pool already exists or existence read failed')
 if step in ['create','mint']:
  oracle=query('vm/qeval',IMD+'.OraclePrice()',MAINNET)[0]
  match=re.fullmatch(r'\((\d+) uint64\)\s*\(true bool\)\s*\(".*" string\)\s*',oracle,re.S)
  if not match or abs(int(match[1])-plan['gnot_usd_8'])*100>plan['gnot_usd_8']*3:raise RuntimeError('fresh mainnet oracle unavailable or differs >3% from market')
 if step=='mint':
  text=query('vm/qeval',POOL+'.GetSlot0SqrtPriceX96('+json.dumps(pool)+')',MAINNET)[0]
  match=re.fullmatch(r'\("(\d+)" string\)\s*\(undefined\)\s*',text)
  if not match:raise RuntimeError('cannot verify existing pool price')
  sqrt=int(match[1]);native=(1000000*sqrt*sqrt+(1<<192)-1)//(1<<192)
  if native>plan['lp_max']:raise RuntimeError('current pool price exceeds liquidity cap')
  plan['minWugnot']=native*99//100
 return plan

def reconcile(step,tx_hash):
 from verify_onyx import fields
 pending=STATE/(step+'.pending.json')
 if not pending.exists():raise RuntimeError('no pending intent for this step')
 record=json.loads(pending.read_text());cmd=record['command']
 status(MAINNET,'gnoland-1')
 digest=bytes.fromhex(tx_hash) if re.fullmatch(r'[a-fA-F0-9]{64}',tx_hash) else base64.b64decode(tx_hash,validate=True)
 if len(digest)!=32:raise RuntimeError('invalid transaction hash')
 result=fetch(MAINNET+'/tx?hash=0x'+digest.hex()).get('result')
 if not result or int(result.get('height',0))<1:raise RuntimeError('inclusion is unverified; preserve intent')
 raw=base64.b64decode(result['tx'],validate=True)
 if hashlib.sha256(raw).digest()!=digest:raise RuntimeError('transaction hash mismatch')
 executed=result['tx_result'];base=executed.get('ResponseBase',executed)
 if base.get('Error') or base.get('error') or base.get('code'):raise RuntimeError('transaction failed on-chain; preserve record and review explicitly')
 tx=fields(raw);messages=tx[1]
 if len(messages)!=1:raise RuntimeError('expected exactly one authorized call')
 message=fields(messages[0]);call=fields(message[2][0]);value=lambda flag:cmd[cmd.index(flag)+1] if flag in cmd else ''
 expected={1:[OWNER],2:[value('-send')] if value('-send') else [],3:[value('-max-deposit')],4:[value('-pkgpath')],5:[value('-func')],6:[cmd[i+1] for i,v in enumerate(cmd) if v=='-args']}
 if message[1]!=[b'/vm.m_call'] or any([v.decode() for v in call.get(k,[])]!=values for k,values in expected.items()):raise RuntimeError('included call differs from approved intent')
 fee=fields(tx[2][0])
 if fee[1]!=[int(value('-gas-wanted'))*2] or fee[2]!=[value('-gas-fee').encode()]:raise RuntimeError('included fee differs from approved intent')
 record.update(hash_hex=digest.hex(),height=result['height'],verified_result=executed,reconciled_at=datetime.now(timezone.utc).isoformat())
 pending.write_text(json.dumps(record,indent=2)+'\n');pending.rename(STATE/(step+'.confirmed.json'))
 print('Verified exact mainnet call and inclusion; archived intent. No transaction submitted.')

def main(argv=None):
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',choices=STEPS);p.add_argument('--reconcile',choices=STEPS);p.add_argument('--hash');p.add_argument('--gnokey',default=str(Path.home()/'.gno/bin/gnokey'));p.add_argument('--out',type=Path);a=p.parse_args(argv)
 if a.reconcile:
  if a.execute or not a.hash:raise RuntimeError('reconcile requires --hash and no --execute')
  return reconcile(a.reconcile,a.hash)
 plan=read_plan()
 if a.execute and ((a.execute=='wrap' and not plan['wrap']) or (a.execute in ['approve-swap','swap'] and plan.get('gns_buy',1)==0)):
  raise RuntimeError('step unnecessary with current balances; skip it')
 if a.execute:plan=preflight(a.execute,plan)
 print('Network: gnoland-1; RPC '+MAINNET+'; signer imara-dev '+OWNER)
 print(json.dumps(plan,indent=2))
 if a.out:a.out.write_text(json.dumps(plan,indent=2)+'\n')
 for step in ([a.execute] if a.execute else STEPS):
  cmd,caps=build_command(step,plan,a.gnokey);print('\n'+step+': '+shlex.join(cmd));print(json.dumps(caps),flush=True)
 if not a.execute:
  print('\nREAD ONLY PLAN. Optional after protocol activation and normal funding. Re-run --execute STEP; each command requires its own terminal yes.');return 0
 if os.environ.get('GITHUB_ACTIONS')=='true':raise RuntimeError('mainnet key stays local')
 STATE.mkdir(parents=True,exist_ok=True,mode=0o700)
 with (STATE/'lock').open('w') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  if list(STATE.glob('*.pending.json')):raise RuntimeError('pending mainnet intent; reconcile read-only, never retry automatically')
  if (STATE/(a.execute+'.confirmed.json')).exists():raise RuntimeError('step already confirmed')
  # The exact displayed command and all caps are fixed before approval.
  with open('/dev/tty','w') as tty, open('/dev/tty','r') as terminal_input:
   if not confirmation(tty,terminal_input):raise RuntimeError('not authorized; no gnokey command executed')
  status(MAINNET,'gnoland-1')
  if time.time()>min(plan['deadline']-60,plan.get('review_by',plan['deadline']-60)):raise RuntimeError('plan expired while waiting; run again and review a new command')
  balance=json.loads(query('bank/balances/'+OWNER,'',MAINNET)[0]);native=int(re.fullmatch(r'(\d+)ugnot',balance)[1])
  if native<caps['send_ugnot']+caps['gas_fee_ugnot']+caps['max_deposit_ugnot']:raise RuntimeError('insufficient native balance for full stated cap')
  listing=subprocess.run([a.gnokey,'list'],capture_output=True,text=True,timeout=15)
  if listing.returncode or ('imara-dev (local) - addr: '+OWNER+' ') not in listing.stdout:raise RuntimeError('local imara-dev key does not match approved deployer address')
  pending=STATE/(a.execute+'.pending.json');record={'at':datetime.now(timezone.utc).isoformat(),'command':cmd,'caps':caps,'plan':plan};pending.write_text(json.dumps(record,indent=2)+'\n');pending.chmod(0o600)
  result=subprocess.run(cmd,timeout=600)
  # A CLI exit alone is insufficient to reconcile a mainnet broadcast. Require
  # the operator to record the hash and verify inclusion before the next step.
  print('Mainnet intent retained at '+str(pending)+'. Record the hash and reconcile inclusion before the next command. No automatic retry.')
  return result.returncode
if __name__=='__main__':raise SystemExit(main())
