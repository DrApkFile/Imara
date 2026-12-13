import importlib.util,io,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('payments_onyx',Path(__file__).with_name('onyx.py'))
ops=importlib.util.module_from_spec(spec);spec.loader.exec_module(ops)

class OnyxOperations(unittest.TestCase):
 def test_new_deployment_plans_pin_onyx_new_paths_and_caps(self):
  for step,path in [('deploy-kit',ops.KIT),('deploy-example',ops.EXAMPLE)]:
   command,expanded,gas,fee,deposit=ops.plan(step)
   self.assertEqual(command[:2],['bash','scripts/deploy-onyx.sh'])
   self.assertEqual(expanded[expanded.index('-chainid')+1],'onyx-1')
   self.assertEqual(expanded[expanded.index('-remote')+1],'https://rpc.onyx.testnets.gno.land:443')
   self.assertEqual(expanded[expanded.index('-pkgpath')+1],path)
   self.assertEqual(expanded[-1],'imara-dev');self.assertEqual((gas,fee,deposit),(60000000,75000,5000000))
 def test_dry_plan_does_not_read_chain_keys_or_broadcast(self):
  with patch.object(sys,'argv',['onyx.py','deploy-kit']),patch.object(ops,'query') as query,patch.object(ops,'status') as status,patch.object(ops.subprocess,'run') as run,patch('sys.stdout',new=io.StringIO()):
   ops.main();query.assert_not_called();status.assert_not_called();run.assert_not_called()
 def test_pending_intent_blocks_new_signing(self):
  with tempfile.TemporaryDirectory() as directory,patch.object(ops,'STATE',Path(directory)),patch.object(sys,'argv',['onyx.py','deploy-kit','--submit']),patch.object(ops.subprocess,'run') as run,patch('sys.stdout',new=io.StringIO()):
   Path(directory,'prior.pending.json').write_text('{}')
   with self.assertRaisesRegex(RuntimeError,'pending intent'):ops.main()
   run.assert_not_called()
 def test_confirmed_step_cannot_be_repeated(self):
  with tempfile.TemporaryDirectory() as directory,patch.object(ops,'STATE',Path(directory)),patch.object(sys,'argv',['onyx.py','deploy-kit','--submit']),patch.object(ops.subprocess,'run') as run,patch('sys.stdout',new=io.StringIO()):
   Path(directory,'deploy-kit.confirmed.json').write_text('{}')
   with self.assertRaisesRegex(RuntimeError,'already confirmed'):ops.main()
   run.assert_not_called()
 def test_ci_cannot_access_the_local_signer(self):
  with patch.dict('os.environ',{'GITHUB_ACTIONS':'true'}),patch.object(sys,'argv',['onyx.py','deploy-kit','--submit']),patch.object(ops.subprocess,'run') as run,patch('sys.stdout',new=io.StringIO()):
   with self.assertRaisesRegex(RuntimeError,'local only'):ops.main()
   run.assert_not_called()
 def test_inert_dependency_blocks_every_payment_before_signing(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);out=root/'evidence';out.mkdir();(out/'proof-plan.json').write_text(json.dumps({'expires_at':9999999,'merchant':ops.OWNER,'request_id':1}))
   for step in ['request','approve','checkout']:
    with patch.object(ops,'STATE',root/step),patch.object(ops,'OUT',out),patch.object(ops,'status',return_value={'sync_info':{'latest_block_height':'1'}}),patch.object(ops,'query',return_value=(json.dumps({'path':ops.KIT,'status':'inert'}),{})),patch.object(sys,'argv',['onyx.py',step,'--submit']),patch.object(ops.subprocess,'run') as run,patch('sys.stdout',new=io.StringIO()):
     with self.assertRaisesRegex(RuntimeError,'dependency not ready'):ops.main()
     run.assert_not_called()
class ReadOnlyStatus(unittest.TestCase):
 def load(self):
  spec=importlib.util.spec_from_file_location('payments_status',Path(__file__).with_name('status.py'))
  module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
 def test_status_reads_only_the_two_new_paths_without_signing(self):
  module=self.load();paths=[]
  def query(_,path):paths.append(path);return json.dumps({'path':path,'status':'inert'}),{}
  with patch.object(sys,'argv',['status.py']),patch.object(module,'status',return_value={'sync_info':{'latest_block_height':'1'}}),patch.object(module,'query',side_effect=query),patch.object(module.operations.subprocess,'run') as run,patch('sys.stdout',new=io.StringIO()):
   module.main();run.assert_not_called()
  self.assertEqual(paths,[module.KIT,module.EXAMPLE])
 def test_inert_packages_block_even_preparation_of_a_payment(self):
  module=self.load()
  with patch.object(sys,'argv',['status.py','--prepare-proof']),patch.object(module,'status',return_value={'sync_info':{'latest_block_height':'1'}}),patch.object(module,'query',side_effect=lambda _,path:(json.dumps({'path':path,'status':'inert'}),{})),patch.object(module.operations.subprocess,'run') as run,patch('sys.stdout',new=io.StringIO()):
   with self.assertRaisesRegex(RuntimeError,'must be active'):module.main()
   run.assert_not_called()
if __name__=='__main__':unittest.main()
