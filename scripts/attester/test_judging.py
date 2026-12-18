from datetime import datetime, timezone
from pathlib import Path
import re
import unittest
from unittest.mock import patch
import demo_schedule
import funding
import mainnet_plan
import schedule

class JudgingTests(unittest.TestCase):
    def test_demo_and_market_share_the_continuous_judging_window(self):
        now = datetime(2026, 12, 16, 14, tzinfo=timezone.utc)
        self.assertIsNotNone(schedule.active_window(now))
        self.assertIsNotNone(demo_schedule.active_window(now))

    def test_funding_distinguishes_gas_from_storage_and_all_trigger_sources(self):
        balances = {address: 100_000_000 for _, address in funding.bot.KEYS}
        report = funding.projection(balances, datetime(2026, 12, 25, tzinfo=timezone.utc))
        self.assertEqual((report['remote_slots_per_key'], report['all_slots_per_key']), (144, 216))
        for row in report['attesters']:
            self.assertTrue(row['covers_gas_only'])
            self.assertFalse(row['covers_gas_and_storage_ceiling'])
            self.assertEqual(row['shortfall_ugnot'], 40_400_000)

    def test_expired_window_needs_no_future_funding(self):
        balances = {address: 0 for _, address in funding.bot.KEYS}
        report = funding.projection(balances, schedule.PRIMARY_END)
        self.assertEqual(report['all_slots_per_key'], 0)
        self.assertTrue(all(row['covers_gas_and_storage_ceiling'] for row in report['attesters']))

    def test_mainnet_absent_paths_never_fetch_quotes_or_keys(self):
        with patch.object(mainnet_plan, 'status', return_value={'sync_info': {'latest_block_height': '1'}}), \
             patch.object(mainnet_plan, 'query', side_effect=lambda _, path, rpc: ('{"path":"'+path+'","status":"absent"}', {})), \
             patch.object(mainnet_plan.bot, 'collect') as collect:
            result = mainnet_plan.prepare()
            self.assertEqual(result['state'], 'not_deployed')
            self.assertFalse(result['broadcast_enabled'])
            collect.assert_not_called()

    def test_mainnet_commands_pin_new_keys_chain_rpc_and_caps(self):
        for name, _ in mainnet_plan.KEYS:
            command = mainnet_plan.command(name, 1234567)
            for flag, value in [('-chainid', 'gnoland-1'), ('-remote', 'https://rpc.gno.land:443'),
                                ('-gas-wanted', '3000000'), ('-gas-fee', '3750ugnot'), ('-max-deposit', '10000ugnot')]:
                self.assertEqual(command[command.index(flag)+1], value)
            self.assertEqual(command[-1], name)
            self.assertNotEqual(name, 'imara-dev')

    def test_mainnet_workflow_signs_only_behind_two_variables(self):
        root = Path(__file__).resolve().parents[2]
        workflow = (root/'.github/workflows/mainnet-attester.yml').read_text()
        plan, sign = workflow.split('\n  sign:\n')
        self.assertIn("vars.IMARA_MAINNET_ATTESTERS_ENABLED == 'true'", plan)
        self.assertNotIn('${{ secrets.', plan)
        for gate in ("vars.IMARA_MAINNET_ATTESTERS_ENABLED == 'true' &&",
                     "vars.IMARA_MAINNET_SIGNING == 'true' &&", "github.ref == 'refs/heads/main'"):
            self.assertIn(gate, sign.split('runs-on:')[0])
        self.assertEqual(sorted(set(re.findall(r'secrets\.(\w+)', sign))),
                         list(mainnet_plan.SECRET_NAMES))
        self.assertIn("'fc88fda087bf7cc548bf725bde006feff7643ce9'", sign)
        self.assertIn('scripts/attester/mainnet_post.py', sign)
        self.assertNotIn('run_ci.py', workflow)
        self.assertNotIn('-simulate', Path(mainnet_plan.__file__).with_name('mainnet_post.py').read_text().replace("'-simulate' in public", ''))
        self.assertNotIn('subprocess', Path(mainnet_plan.__file__).read_text())
        # The trigger only dispatches this workflow; signing stays behind the two repo variables above.
        toml = (root/'scripts/cloudflare/wrangler-mainnet.toml').read_text()
        self.assertIn('IMARA_MAINNET_ENABLED = ', toml)
        self.assertNotIn('MNEMONIC', toml)
        worker = (root/'scripts/cloudflare/mainnet-worker.mjs').read_text()
        self.assertIn('/mainnet-attester.yml/dispatches', worker)
        for absent in ('MNEMONIC', 'gnokey', 'rpc.gno.land'):
            self.assertNotIn(absent, worker)

if __name__ == '__main__': unittest.main()
