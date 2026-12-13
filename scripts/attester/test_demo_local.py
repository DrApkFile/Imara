from argparse import Namespace
from datetime import datetime, timezone, timedelta
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import bot
import demo_local as demo
import demo_schedule as schedule

ACTIVE = datetime(2026, 12, 12, tzinfo=timezone.utc)
STATUS = {'result': {'node_info': {'network': 'onyx-1'}, 'sync_info': {
    'catching_up': False, 'latest_block_height': '100'}}}
ACCOUNT = json.dumps({'BaseAccount': {'address': demo.ADDRESS, 'sequence': '2'}})
PRICE = {'available': True, 'dollar': True, 'height': 101, 'raw': 'fixture'}

class DemoLocalTests(unittest.TestCase):
    def setUp(self):
        # These local-run scenarios use fake RPC/key/subprocess responses.
        # The CI-refusal case explicitly overrides this simulated environment.
        local = patch.dict('os.environ', {'GITHUB_ACTIONS': 'false'})
        local.start()
        self.addCleanup(local.stop)

    def test_indexer_fallback_requires_the_actual_onyx_chain_and_a_fresh_block(self):
        for chain, age, accepted in [('onyx-1', 1, True), ('gnoland-1', 1, False),
                                     ('onyx-1', 121, False), ('onyx-1', -31, False)]:
            values = [io.StringIO(json.dumps({'data': {'latestBlockHeight': 123}})),
                      io.StringIO(json.dumps({'data': {'getBlocks': [{
                          'height': 123, 'chain_id': chain,
                          'time': (ACTIVE - timedelta(seconds=age)).isoformat()}]}}))]
            with patch.object(demo, 'urlopen', side_effect=values):
                if accepted:
                    self.assertEqual(demo.indexed_status(ACTIVE)['node_info']['network'], 'onyx-1')
                else:
                    with self.assertRaises(bot.Refused):
                        demo.indexed_status(ACTIVE)

    def test_demo_readback_uses_actual_dollar_price_and_height_from_raw_render(self):
        import io as streams
        good = b'# Imara\n**DEMO**\nPrice (USD/GNOT, 8 decimals): 100000000; DEMO DemoFeed; set at height 101.'
        with patch.object(demo, 'urlopen', return_value=streams.BytesIO(good)):
            observed = demo.price()
            self.assertTrue(observed['available'])
            self.assertTrue(observed['dollar'])
            self.assertEqual(observed['height'], 101)
        with patch.object(demo, 'urlopen', return_value=streams.BytesIO(b'# Imara\n**DEMO**\n**Frozen: price unavailable**')):
            self.assertFalse(demo.price()['available'])

    def arguments(self, root):
        password = root / 'password'
        password.write_text('private-invalid-test-fixture\n')
        password.chmod(0o600)
        return Namespace(submit=True, reconcile=False, state_dir=root, gnokey='gnokey',
                         keybase=root / 'keys', password_file=password)

    def test_CI_refuses_before_any_rpc_key_or_signing(self):
        with tempfile.TemporaryDirectory() as root, patch.dict('os.environ', {'GITHUB_ACTIONS': 'true'}), \
             patch.object(demo, 'rpc_read') as read:
            with self.assertRaisesRegex(bot.Refused, 'LOCAL ONLY'):
                demo.refresh(self.arguments(Path(root)), {'at': 'fixture'})
            read.assert_not_called()

    def test_pause_refuses_before_key_access(self):
        with tempfile.TemporaryDirectory() as root, \
             patch.object(schedule, 'utcnow', return_value=schedule.PRIMARY_END), \
             patch.object(demo, 'rpc_read') as read:
            record = {'at': 'fixture'}
            demo.refresh(self.arguments(Path(root)), record)
            self.assertEqual(record['state'], 'paused')
            read.assert_not_called()

    def test_wrong_chain_refuses_before_signing(self):
        wrong = {'result': {'node_info': {'network': 'gnoland-1'}, 'sync_info': {'catching_up': False}}}
        with tempfile.TemporaryDirectory() as root, \
             patch.object(schedule, 'utcnow', return_value=ACTIVE), \
             patch.object(demo, 'rpc_read', return_value=wrong), \
             patch.object(demo, 'query', return_value=ACCOUNT):
            with self.assertRaisesRegex(bot.Refused, 'wrong chain'):
                demo.refresh(self.arguments(Path(root)), {'at': 'fixture'})

    def test_success_redacts_secrets_and_verifies_exact_demo_price(self):
        def run(args, **kwargs):
            if args[1] == 'list':
                return subprocess.CompletedProcess(args, 0, f'imara-dev (local) - addr: {demo.ADDRESS} pub: fixture')
            self.assertEqual(args[args.index('-pkgpath') + 1], demo.REALM)
            self.assertEqual(args[args.index('-chainid') + 1], 'onyx-1')
            self.assertEqual(args[args.index('-args') + 1], '100000000')
            self.assertEqual(args[args.index('-max-deposit') + 1], '10000ugnot')
            return subprocess.CompletedProcess(args, 0, 'OK!\nTX HASH: fixture\nHEIGHT: 101\nprivate-invalid-test-fixture')
        with tempfile.TemporaryDirectory() as root, \
             patch.object(schedule, 'utcnow', return_value=ACTIVE), \
             patch.object(demo, 'rpc_read', return_value=STATUS), \
             patch.object(demo, 'query', return_value=ACCOUNT), \
             patch.object(demo, 'price', return_value=PRICE), patch('sys.stdout', new=io.StringIO()):
            args = self.arguments(Path(root));record = {'at': 'fixture'}
            demo.refresh(args, record, run)
            self.assertEqual(record['state'], 'success')
            self.assertNotIn('private-invalid-test-fixture', json.dumps(record))
            self.assertFalse((Path(root) / 'pending.json').exists())

    def test_unknown_broadcast_blocks_future_signing_until_fresh_state_is_observed(self):
        with tempfile.TemporaryDirectory() as root:
            args = self.arguments(Path(root));pending = Path(root) / 'pending.json'
            demo.write_json(pending, {'before_height': 100})
            with patch.object(demo, 'price', return_value={**PRICE, 'height': 90}), \
                 patch.object(demo, 'rpc_read') as read:
                with self.assertRaisesRegex(bot.Refused, 'unresolved'):
                    demo.refresh(args, {'at': 'fixture'})
                read.assert_not_called()
                self.assertTrue(pending.exists())
            with patch.object(demo, 'price', return_value=PRICE), \
                 patch.object(demo, 'rpc_read') as read:
                record = {'at': 'fixture'}
                demo.refresh(args, record)
                self.assertEqual(record['state'], 'prior refresh observed; no new transaction')
                read.assert_not_called()
                self.assertFalse(pending.exists())

    def test_timeout_persists_intent_and_never_retries(self):
        calls = []
        def run(args, **kwargs):
            calls.append(args)
            if args[1] == 'list':
                return subprocess.CompletedProcess(args, 0, f'imara-dev (local) - addr: {demo.ADDRESS} pub: fixture')
            raise subprocess.TimeoutExpired(args, 90)
        with tempfile.TemporaryDirectory() as root, \
             patch.object(schedule, 'utcnow', return_value=ACTIVE), \
             patch.object(demo, 'rpc_read', return_value=STATUS), \
             patch.object(demo, 'query', return_value=ACCOUNT), patch('sys.stdout', new=io.StringIO()):
            with self.assertRaisesRegex(bot.Refused, 'no automatic retry'):
                demo.refresh(self.arguments(Path(root)), {'at': 'fixture'}, run)
            self.assertEqual(sum(x[1] == 'maketx' for x in calls), 1)
            self.assertTrue((Path(root) / 'pending.json').exists())

    def test_main_writes_private_per_run_log_and_clear_failure_message(self):
        with tempfile.TemporaryDirectory() as root, \
             patch.object(demo, 'refresh', side_effect=bot.Refused('read unavailable')), \
             patch('sys.stderr', new=io.StringIO()) as error:
            self.assertEqual(demo.main(['--state-dir', root, '--submit']), 1)
            self.assertIn('DEMO REFRESH FAILED: read unavailable', error.getvalue())
            logs = list((Path(root) / 'runs').glob('*.json'))
            self.assertEqual(len(logs), 1)
            self.assertEqual(logs[0].stat().st_mode & 0o777, 0o600)
            self.assertIn('read unavailable', (Path(root) / 'demo-feed.log').read_text())

    def test_timer_is_persistent_twenty_minutes_and_has_explicit_stop_dates(self):
        root = Path(__file__).resolve().parents[2]
        timer = (root / 'scripts/systemd/imara-demo-refresh.timer').read_text()
        self.assertIn('Persistent=true', timer)
        self.assertIn('*:00,20,40:00 UTC', timer)
        self.assertIn('2026-12-16 00..12:', timer)
        self.assertIn('2026-12-17 12..23:', timer)
        self.assertIn('2026-12-18 ', timer)
        self.assertNotIn('2026-12-19 ', timer)

    def test_read_retries_transport_failures_with_backoff_before_success(self):
        with patch.object(demo, 'fetch_json', side_effect=[TimeoutError('slow'), OSError('DNS'), STATUS]) as read, \
             patch.object(demo.time, 'sleep') as sleep, patch('sys.stderr', new=io.StringIO()):
            self.assertEqual(demo.rpc_read('/status', 'fixture'), STATUS)
            self.assertEqual(read.call_count, 3)
            self.assertEqual([call.args[0] for call in sleep.call_args_list], [2, 4])

    def test_exhausted_read_preserves_the_reason_and_never_accesses_keys(self):
        with patch.object(demo, 'fetch_json', side_effect=TimeoutError('RPC unavailable')) as read, \
             patch.object(demo.time, 'sleep'), patch('sys.stderr', new=io.StringIO()), \
             patch.object(demo.subprocess, 'run') as signing:
            with self.assertRaisesRegex(demo.ReadUnavailable, 'after 3 attempts: RPC unavailable'):
                demo.rpc_read('/status', 'fixture')
            self.assertEqual(read.call_count, 3)
            signing.assert_not_called()

    def test_json_rpc_error_is_a_retryable_read_failure_with_a_clear_reason(self):
        with patch.object(demo, 'fetch_json', side_effect=[{'error': {'message': 'upstream unavailable'}}, STATUS]), \
             patch.object(demo.time, 'sleep'), patch('sys.stderr', new=io.StringIO()) as errors:
            self.assertEqual(demo.rpc_read('/status', 'fixture'), STATUS)
            self.assertIn('upstream unavailable', errors.getvalue())

    def test_string_false_is_synced_and_true_status_is_retried_read_only(self):
        catching = {'result': {'node_info': {'network': 'onyx-1'}, 'sync_info': {
            'catching_up': 'true', 'latest_block_height': '100'}}}
        good = {'result': {'node_info': {'network': 'onyx-1'}, 'sync_info': {
            'catching_up': 'false', 'latest_block_height': '101'}}}
        with patch.object(demo, 'rpc_read', side_effect=[catching, good]) as read, \
             patch.object(demo.time, 'sleep'), patch('sys.stdout', new=io.StringIO()):
            self.assertEqual(demo.chain_status({})['sync_info']['latest_block_height'], '101')
            self.assertEqual(read.call_count, 2)

    def test_wrong_chain_does_not_use_indexer_to_override_the_answer(self):
        wrong = {'result': {'node_info': {'network': 'gnoland-1'}}}
        with patch.object(demo, 'rpc_read', return_value=wrong), patch.object(demo, 'indexed_status') as indexer:
            with self.assertRaisesRegex(bot.Refused, 'wrong chain'):
                demo.chain_status({})
            indexer.assert_not_called()

    def test_failed_read_preflight_never_reaches_local_key_or_signing(self):
        with tempfile.TemporaryDirectory() as root, patch.object(schedule, 'utcnow', return_value=ACTIVE), \
             patch.object(demo, 'rpc_read', side_effect=demo.ReadUnavailable('RPC timed out')), \
             patch.object(demo, 'indexed_status', side_effect=demo.ReadUnavailable('indexer timed out')):
            run = unittest.mock.Mock()
            with self.assertRaisesRegex(demo.ReadUnavailable, 'indexer timed out'):
                demo.refresh(self.arguments(Path(root)), {'at': 'fixture'}, run)
            run.assert_not_called()
            self.assertFalse((Path(root) / 'pending.json').exists())

    def retry_case(self, root, outputs, prices=None):
        calls = []
        def run(args, **kwargs):
            if args[1] == 'list':
                return subprocess.CompletedProcess(args, 0, f'imara-dev (local) - addr: {demo.ADDRESS} pub: fixture')
            calls.append(args)
            code, output = outputs.pop(0)
            return subprocess.CompletedProcess(args, code, output)
        patches = [patch.object(schedule, 'utcnow', return_value=ACTIVE),
                   patch.object(demo, 'rpc_read', return_value=STATUS),
                   patch.object(demo, 'query', return_value=ACCOUNT),
                   patch.object(demo, 'price', side_effect=prices or [PRICE]),
                   patch.object(demo.time, 'sleep'), patch('sys.stdout', new=io.StringIO())]
        for item in patches:
            item.start();self.addCleanup(item.stop)
        return calls, run

    def test_only_proven_account_reads_before_broadcast_may_retry(self):
        failure = (1, 'context deadline exceeded\n0 /client/maketx.go:216 - query account\n')
        success = (0, 'OK!\nTX HASH: fixture\nHEIGHT: 101\n')
        with tempfile.TemporaryDirectory() as root:
            calls, run = self.retry_case(root, [failure, failure, success])
            record = {'at': 'fixture'}
            demo.refresh(self.arguments(Path(root)), record, run)
            self.assertEqual(len(calls), 3)
            self.assertEqual(len(record['prebroadcast_account_failures']), 2)
            self.assertEqual(record['state'], 'success')
            self.assertFalse((Path(root) / 'pending.json').exists())

    def test_three_proven_prebroadcast_failures_leave_no_uncertain_intent(self):
        failure = (1, 'context deadline exceeded\n0 /client/maketx.go:216 - query account\n')
        with tempfile.TemporaryDirectory() as root:
            calls, run = self.retry_case(root, [failure] * 3)
            with self.assertRaisesRegex(bot.Refused, 'no transaction sent'):
                demo.refresh(self.arguments(Path(root)), {'at': 'fixture'}, run)
            self.assertEqual(len(calls), 3)
            self.assertFalse((Path(root) / 'pending.json').exists())

    def test_broadcast_trace_is_never_retried_even_if_it_mentions_query_account(self):
        with tempfile.TemporaryDirectory() as root:
            calls, run = self.retry_case(root, [(1, ' - query account\n - broadcasting bytes\ncontext deadline exceeded')])
            with self.assertRaisesRegex(bot.Refused, 'pending intent retained'):
                demo.refresh(self.arguments(Path(root)), {'at': 'fixture'}, run)
            self.assertEqual(len(calls), 1)
            self.assertTrue((Path(root) / 'pending.json').exists())

    def test_window_closing_after_proven_read_failure_leaves_no_pending_broadcast(self):
        with tempfile.TemporaryDirectory() as root:
            calls, run = self.retry_case(root, [(1, '0 /client/maketx.go:216 - query account\n')])
            with patch.object(schedule, 'require_window', side_effect=[None, None, bot.Refused('window closed')]):
                with self.assertRaisesRegex(bot.Refused, 'window closed'):
                    demo.refresh(self.arguments(Path(root)), {'at': 'fixture'}, run)
            self.assertEqual(len(calls), 1)
            self.assertFalse((Path(root) / 'pending.json').exists())

    def test_delayed_confirmed_readback_retries_reads_without_resubmitting(self):
        with tempfile.TemporaryDirectory() as root:
            calls, run = self.retry_case(root, [(0, 'OK!\nTX HASH: fixture\nHEIGHT: 101\n')],
                                        [{**PRICE, 'height': 100}, {**PRICE, 'height': 100}, PRICE])
            record = {'at': 'fixture'}
            demo.refresh(self.arguments(Path(root)), record, run)
            self.assertEqual(len(calls), 1)
            self.assertEqual(record['state'], 'success')

    def test_confirmed_transaction_keeps_hash_if_all_readback_reads_are_unavailable(self):
        with tempfile.TemporaryDirectory() as root:
            calls, run = self.retry_case(root, [(0, 'OK!\nTX HASH: fixture\nHEIGHT: 101\n')],
                                        [demo.ReadUnavailable('render unavailable after 3 reads')])
            with self.assertRaisesRegex(demo.ReadUnavailable, 'render unavailable'):
                demo.refresh(self.arguments(Path(root)), {'at': 'fixture'}, run)
            self.assertEqual(len(calls), 1)
            intent = json.loads((Path(root) / 'pending.json').read_text())
            self.assertEqual(intent['tx_hash'], 'fixture')
            self.assertEqual(intent['tx_height'], 101)

    def test_stale_prior_refresh_can_be_reconciled_without_resubmission(self):
        with tempfile.TemporaryDirectory() as root:
            args = self.arguments(Path(root));pending = Path(root) / 'pending.json'
            demo.write_json(pending, {'before_height': 100})
            with patch.object(demo, 'price', return_value={**PRICE, 'height': None, 'available': False, 'dollar': False}), \
                 patch.object(demo, 'query', side_effect=['(101 int64)', '(100000000 uint64)']), \
                 patch.object(demo.subprocess, 'run') as run:
                demo.refresh(args, {'at': 'fixture'})
                run.assert_not_called()
                self.assertFalse(pending.exists())

    def test_different_stored_price_does_not_clear_an_uncertain_intent(self):
        with tempfile.TemporaryDirectory() as root:
            args = self.arguments(Path(root));pending = Path(root) / 'pending.json'
            demo.write_json(pending, {'before_height': 100})
            with patch.object(demo, 'price', return_value={**PRICE, 'height': None, 'available': False, 'dollar': False}), \
                 patch.object(demo, 'query', side_effect=['(101 int64)', '(200000000 uint64)']):
                with self.assertRaisesRegex(bot.Refused, 'unresolved'):
                    demo.refresh(args, {'at': 'fixture'})
                self.assertTrue(pending.exists())
