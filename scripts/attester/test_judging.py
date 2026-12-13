from datetime import datetime, timezone
from pathlib import Path
import unittest
from unittest.mock import patch
import demo_schedule
import funding
import mainnet_plan
import schedule

class JudgingTests(unittest.TestCase):
    def test_demo_authorization_still_pauses_while_market_feed_is_continuous(self):
        now = datetime(2026, 12, 16, 14, tzinfo=timezone.utc)
        self.assertIsNotNone(schedule.active_window(now))
        self.assertIsNone(demo_schedule.active_window(now))

    def test_funding_distinguishes_gas_from_storage_and_all_trigger_sources(self):
        balances = {address: 100_000_000 for _, address in funding.bot.KEYS}
        report = funding.projection(balances, datetime(2026, 12, 21, tzinfo=timezone.utc))
        self.assertEqual((report['remote_slots_per_key'], report['all_slots_per_key']), (144, 216))
        for row in report['attesters']:
            self.assertTrue(row['covers_gas_only'])
            self.assertFalse(row['covers_gas_and_storage_ceiling'])
            self.assertEqual(row['shortfall_ugnot'], 35_000_000)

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
                                ('-gas-wanted', '20000000'), ('-gas-fee', '25000ugnot'), ('-max-deposit', '100000ugnot')]:
                self.assertEqual(command[command.index(flag)+1], value)
            self.assertEqual(command[-1], name)
            self.assertNotEqual(name, 'imara-dev')

    def test_mainnet_workflow_remains_public_plan_only_and_disabled(self):
        root = Path(__file__).resolve().parents[2]
        workflow = (root/'.github/workflows/mainnet-attester.yml').read_text()
        self.assertIn("vars.IMARA_MAINNET_ATTESTERS_ENABLED == 'true'", workflow)
        self.assertNotIn('${{ secrets.', workflow)
        self.assertNotIn('run_ci.py', workflow)
        self.assertNotIn('subprocess', Path(mainnet_plan.__file__).read_text())
        self.assertIn('IMARA_MAINNET_ENABLED = "false"', (root/'scripts/cloudflare/wrangler-mainnet.toml').read_text())

if __name__ == '__main__': unittest.main()
