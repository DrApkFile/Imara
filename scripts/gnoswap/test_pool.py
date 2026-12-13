import importlib.util,io,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parent))
import mainnet,onyx
from plan import opening_price
from verify_onyx import fields,coin_amount
class PoolSafety(unittest.TestCase):
 def plan(self):return dict(opening_price(3854220),deadline=9999999999,gns_fee=100000000,swap_max=26000000,lp_max=27000000,wrap=53000000)
 def test_q96_uses_ugnot_units_despite_wrapped_token_decimals_zero(self):
  p=opening_price(3854220);s=int(p['sqrtPriceX96'])
  self.assertEqual(p['wugnot_at_open'],25945587)
  self.assertLessEqual(s*s*3854220,100000000*(1<<192))
  self.assertLess(100000000*(1<<192)-s*s*3854220,2*s*3854220+3854220)
 def test_invalid_quote_or_excessive_liquidity_refused(self):
  for amount in [0,-1,1,3700000]:
   with self.assertRaises(ValueError):opening_price(amount)
 def test_every_mainnet_step_pins_real_chain_and_key_and_storage_cap(self):
  for step in mainnet.STEPS:
   cmd,caps=mainnet.build_command(step,self.plan(),'gnokey')
   self.assertEqual(cmd[cmd.index('-chainid')+1],'gnoland-1')
   self.assertEqual(cmd[cmd.index('-remote')+1],'https://rpc.gno.land:443')
   self.assertEqual(cmd[-1],'imara-dev');self.assertIn('-max-deposit',cmd)
   self.assertEqual(int(cmd[cmd.index('-gas-fee')+1].removesuffix('ugnot')),caps['gas_wanted']//800)
 def test_liquidity_approvals_go_to_pool_not_nft_position(self):
  for step in ['approve-imd','approve-lp']:
   cmd,_=mainnet.build_command(step,self.plan(),'gnokey');self.assertEqual(cmd[cmd.index('-args')+1],mainnet.POOL_ADDR)
  for step in ['approve-pool-imd','approve-pool-lp']:
   cmd,*_=onyx.command(step,self.plan());self.assertEqual(cmd[cmd.index('-args')+1],mainnet.POOL_ADDR)
 def test_mainnet_exact_output_has_target_and_hard_maximum(self):
  cmd,_=mainnet.build_command('swap',self.plan(),'gnokey');self.assertIn('100000000',cmd);self.assertIn('26000000',cmd);self.assertIn('-simulate',cmd)
 def test_only_exact_yes_authorizes(self):
  class TTY(io.StringIO):
   def write(self,s):return len(s)
  for answer in ['no\n','YES\n','yes \n','\n','y\n']:
   self.assertFalse(mainnet.confirmation(TTY(answer)))
  self.assertTrue(mainnet.confirmation(TTY('yes\n')))
 def test_dry_plan_never_invokes_gnokey(self):
  with patch.object(mainnet,'read_plan',return_value=self.plan()),patch.object(mainnet.subprocess,'run') as run,patch('sys.stdout',new=io.StringIO()):
   self.assertEqual(mainnet.main([]),0);run.assert_not_called()
 def test_declined_confirmation_never_invokes_gnokey(self):
  class TTY(io.StringIO):
   def write(self,s):return len(s)
  with tempfile.TemporaryDirectory() as directory,patch.object(mainnet,'STATE',Path(directory)),patch.object(mainnet,'read_plan',return_value=self.plan()),patch.object(mainnet,'preflight',side_effect=lambda _,p:p),patch.object(mainnet.subprocess,'run') as run,patch('builtins.open',return_value=TTY('no\n')),patch('sys.stdout',new=io.StringIO()):
   with self.assertRaisesRegex(RuntimeError,'not authorized'):mainnet.main(['--execute','wrap'])
   run.assert_not_called()
 def test_bad_quotes_do_not_become_free_gns(self):
  for text in ['("0" string)\n("0" string)\n(error)', '("12" string)\n("100000000" string)\n("failed" string)']:
   with self.assertRaises(RuntimeError):mainnet.quote_pair(text)
 def test_pending_mainnet_intent_blocks_new_signing(self):
  with tempfile.TemporaryDirectory() as directory,patch.object(mainnet,'STATE',Path(directory)),patch.object(mainnet,'read_plan',return_value=self.plan()),patch.object(mainnet,'preflight',side_effect=lambda _,p:p),patch.object(mainnet.subprocess,'run') as run,patch('sys.stdout',new=io.StringIO()):
   Path(directory,'wrap.pending.json').write_text('{}')
   with self.assertRaisesRegex(RuntimeError,'pending mainnet intent'):mainnet.main(['--execute','wrap'])
   run.assert_not_called()
class ReceiptParsing(unittest.TestCase):
 def test_real_amino_fee_gas_is_zigzag_signed(self):
  import base64
  root=Path(__file__).resolve().parents[2]/'evidence/gnoswap'
  raw=json.loads((root/'wrap-block.json').read_text())['result']['block']['data']['txs'][0]
  fee=fields(fields(base64.b64decode(raw))[2][0])
  self.assertEqual(fee[1],[40000000]);self.assertEqual(fee[1][0]//2,20000000)
 def test_storage_refunds_and_coin_encodings_are_preserved(self):
  self.assertEqual(coin_amount('207800ugnot'),207800)
  self.assertEqual(coin_amount({'denom':'ugnot','amount':600}),600)
  self.assertEqual(coin_amount(None)-coin_amount('600ugnot'),-600)
  with self.assertRaises(ValueError):coin_amount('100imd')
if __name__=='__main__':unittest.main()
