import importlib.util, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('stage_deploy', ROOT/'scripts/mainnet/stage-deploy.py')
stage_deploy = importlib.util.module_from_spec(spec); spec.loader.exec_module(stage_deploy)
spec = importlib.util.spec_from_file_location('tree_digest', ROOT/'scripts/mainnet/tree-digest.py')
tree_digest = importlib.util.module_from_spec(spec); spec.loader.exec_module(tree_digest)


class StageDeployTest(unittest.TestCase):
    def test_staged_protocol_has_no_replace_and_other_files_are_identical(self):
        src = ROOT/'gno/r/imara/mainnet'
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp)/'protocol'
            stage_deploy.stage(src, dst)
            self.assertNotIn('replace', (dst/'gnomod.toml').read_text())
            self.assertIn('module = "gno.land/r/', (dst/'gnomod.toml').read_text())
            for f in src.iterdir():
                if f.name != 'gnomod.toml':
                    self.assertEqual(f.read_bytes(), (dst/f.name).read_bytes(), f.name)

    def test_launch_sheet_digests_match_the_packages(self):
        sheet = (ROOT/'briefing/MAINNET_LAUNCH.md').read_text()
        with tempfile.TemporaryDirectory() as tmp:
            staged = Path(tmp)/'protocol'
            stage_deploy.stage(ROOT/'gno/r/imara/mainnet', staged)
            for pkgdir in (ROOT/'gno/p/imara/mathx', ROOT/'gno/r/imara/oracle', staged):
                value, count = tree_digest.digest(pkgdir)
                self.assertIn(f'{value}  {count} files', sheet, pkgdir.name)

    def test_unknown_replace_form_is_refused(self):
        with self.assertRaises(ValueError):
            stage_deploy.strip_replace('module = "x"\nreplace = "y"\n')


if __name__ == '__main__':
    unittest.main()
