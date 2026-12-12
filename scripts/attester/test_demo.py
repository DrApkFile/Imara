from datetime import datetime, timezone
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import bot
import demo_ci
import schedule

ACTIVE = datetime(2026, 12, 12, tzinfo=timezone.utc)
STATUS = {'result': {'node_info': {'network': 'onyx-1'}, 'sync_info': {'catching_up': False}}}
BUNDLE = {'armor': '-----BEGIN INVALID TEST FIXTURE-----', 'password': 'invalid-unlock-fixture'}

class DemoTests(unittest.TestCase):
    def test_paused_runner_never_restores_a_key_or_broadcasts(self):
        with patch.object(schedule, 'utcnow', return_value=schedule.PRIMARY_END), \
             patch.object(demo_ci, 'rpc_read') as read:
            with self.assertRaises(schedule.Paused):
                demo_ci.execute('gnokey', Path('/unused'), BUNDLE)
            read.assert_not_called()

    def test_mainnet_response_cannot_reach_key_import(self):
        status = {'result': {'node_info': {'network': 'gnoland-1'}, 'sync_info': {'catching_up': False}}}
        with tempfile.TemporaryDirectory() as root, \
             patch.object(schedule, 'utcnow', return_value=ACTIVE), \
             patch.object(demo_ci, 'rpc_read', return_value=status):
            target = Path(root) / 'ephemeral'
            with self.assertRaisesRegex(bot.Refused, 'wrong chain'):
                demo_ci.execute('gnokey', target, BUNDLE)
            self.assertFalse(target.exists())

    def test_success_or_unknown_result_cleans_keys_and_never_retries_transaction(self):
        for outcome in ('success', 'timeout', 'failure'):
            calls = []
            def run(args, **kwargs):
                calls.append(args)
                if args[1] == 'list':
                    output = f'imara-dev (local) - addr: {demo_ci.ADDRESS} pub: fixture'
                elif args[1] == 'maketx':
                    self.assertEqual(args[args.index('-chainid') + 1], 'onyx-1')
                    self.assertEqual(args[args.index('-pkgpath') + 1], demo_ci.REALM)
                    self.assertEqual(args[args.index('-func') + 1], 'SetDemoPrice')
                    self.assertEqual(args[args.index('-args') + 1], '100000000')
                    self.assertNotIn('IMARA_DEMO_KEY_BUNDLE', kwargs['env'])
                    if outcome == 'timeout':
                        raise subprocess.TimeoutExpired(args, 90)
                    output = ('OK!\nTX HASH: fixture' if outcome == 'success' else 'not confirmed')
                    output += BUNDLE['password']
                else:
                    output = 'imported'
                return subprocess.CompletedProcess(args, 0 if outcome != 'failure' or args[1] != 'maketx' else 1, output)
            with tempfile.TemporaryDirectory() as root, \
                 patch.object(schedule, 'utcnow', return_value=ACTIVE), \
                 patch.object(demo_ci, 'rpc_read', return_value=STATUS), \
                 patch.dict('os.environ', {'IMARA_DEMO_KEY_BUNDLE': 'secret-fixture'}), \
                 patch('sys.stdout', new=io.StringIO()) as output:
                target = Path(root) / 'ephemeral'
                if outcome == 'success':
                    self.assertEqual(demo_ci.execute('gnokey', target, BUNDLE, run), 0)
                else:
                    with self.assertRaises((bot.Refused, subprocess.TimeoutExpired)):
                        demo_ci.execute('gnokey', target, BUNDLE, run)
                self.assertFalse(target.exists())
                self.assertEqual(sum(args[1] == 'maketx' for args in calls), 1)
                self.assertNotIn(BUNDLE['password'], output.getvalue())

    def test_wrong_restored_address_and_cutoff_never_broadcast(self):
        for wrong_address in (True, False):
            calls = []
            def run(args, **kwargs):
                calls.append(args)
                output = ('wrong address' if wrong_address else
                          f'imara-dev (local) - addr: {demo_ci.ADDRESS} pub: fixture')
                return subprocess.CompletedProcess(args, 0, output)
            with tempfile.TemporaryDirectory() as root, \
                 patch.object(schedule, 'require_window', side_effect=[True, schedule.Paused('cutoff')]), \
                 patch.object(demo_ci, 'rpc_read', return_value=STATUS):
                target = Path(root) / 'ephemeral'
                with self.assertRaises((bot.Refused, schedule.Paused)):
                    demo_ci.execute('gnokey', target, BUNDLE, run)
                self.assertFalse(target.exists())
                self.assertFalse(any(args[1] == 'maketx' for args in calls))
