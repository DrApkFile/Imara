"""Run mainnet_post.execute against the local v1.9.0 node with the rehearsal keys."""
import json, shutil, sys, subprocess
from pathlib import Path
sys.path.insert(0, '/home/claude/imara/scripts/attester')
import mainnet_plan, mainnet_post, bot

LOCAL = 'http://127.0.0.1:26657'
DEV = 'g1h7qezr7f5arxw27sg2g0vpzs3kv4av004nxumm'
mainnet_plan.RPC, mainnet_plan.CHAIN = LOCAL, 'rehearsal-local'
mainnet_plan.ORACLE = f'gno.land/r/{DEV}/imara/oracle/v1'
mainnet_plan.PATHS = [f'gno.land/p/{DEV}/imara/mathx/v1', mainnet_plan.ORACLE, f'gno.land/r/{DEV}/imara/v2']
mainnet_plan.KEYS = (('rh-att1', 'g1ljp4mqdzr3maqn62tzf999caaz9athz2ss0r73'),
                     ('rh-att2', 'g15k9p8qmtma0e2lpw7f9puwd8tcwrj36s4f2qaa'),
                     ('rh-att3', 'g1cgdzapszd0dp0ucdghe5eufmrccca4jpmq4axd'))
price = int(sys.argv[1])
bot.collect = lambda: (None, None, price)            # local test input, not a quote
real_prepare = mainnet_plan.prepare
def prepare():
    plan = real_prepare()
    plan['chain'] = 'gnoland-1'                       # the guard checks the mainnet chain name
    return plan
mainnet_post.secrets.token_urlsafe = lambda n: 'rehearsal-local-only'
def restore(gnokey, keybase, name, address, mnemonic, password, run):
    if not keybase.exists():
        shutil.copytree('/home/user/rh/keys', keybase)
mainnet_post.restore = restore
code = mainnet_post.execute('/home/user/bin19/gnokey', Path(sys.argv[2]), [' '.join(['w'] * 24)] * 3,
                            prepare=prepare)
print('exit', code)
