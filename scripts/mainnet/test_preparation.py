import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
def module(name,file):
 spec=importlib.util.spec_from_file_location(name,ROOT/'scripts/mainnet'/file)
 result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result);return result

class PreparationTests(unittest.TestCase):
 def test_mainnet_and_rehearsal_protocol_changes_are_limited_to_reviewed_substitutions(self):
  builder=module('imara_mainnet_build','build.py')
  source=ROOT/'gno/r/imara/v2';target=ROOT/'gno/r/imara/mainnet'
  for path in source.glob('*.gno'):
   text=path.read_text()
   for before,after in builder.CHANGES.get(path.name,[]):text=text.replace(before,after)
   self.assertEqual((target/path.name).read_text(),text,path.name)
  for i in range(1,9):
   self.assertTrue(any('TestINV'+str(i) in path.read_text() for path in target.glob('*_test.gno')),'missing invariant '+str(i))
 def test_mainnet_planner_refuses_every_broadcast_switch_before_accessing_keys(self):
  planner=module('imara_mainnet_plan','oracle-plan.py')
  for switch in ('--submit-rehearsal','--force-rehearsal-overwrite'):
   with patch('sys.argv',['oracle-plan.py','mainnet',switch]),patch.object(planner.subprocess,'run') as sign:
    with self.assertRaises(SystemExit) as error:planner.main()
    self.assertEqual(error.exception.code,2);sign.assert_not_called()
 def test_onyx_deployment_caps_reject_invalid_or_increased_limits_before_testing_or_signing(self):
  import os
  for variable,value in [('IMARA_ONYX_GAS_FEE_UGNOT','0'),('IMARA_ONYX_GAS_FEE_UGNOT','10000001'),('IMARA_ONYX_GAS_WANTED','200000001'),('IMARA_ONYX_MAX_DEPOSIT_UGNOT','100000001'),('IMARA_ONYX_GAS_FEE_UGNOT','1;false')]:
   with tempfile.TemporaryDirectory() as temporary:
    Path(temporary,'gnomod.toml').write_text('module = "gno.land/r/test/limits"\ngno = "0.9"\n')
    result=subprocess.run(['bash',str(ROOT/'scripts/deploy-onyx.sh'),temporary,'invalid-fixture'],env={**os.environ,variable:value},text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    self.assertNotEqual(result.returncode,0);self.assertIn('deploy cap',result.stdout)

if __name__=='__main__':unittest.main()
