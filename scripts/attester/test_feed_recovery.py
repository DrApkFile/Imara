from argparse import Namespace
import base64
import hashlib
import io
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import cutoff_budget
import demo_local as demo
import demo_tx
import receipts
import schedule
import topup

NOW = datetime(2026, 12, 21, tzinfo=timezone.utc)

def profile():
    return {'version': 1, 'network': 'onyx-1', 'measured_until': NOW.isoformat(), 'forecast': 'fixture',
            'accounts': [{'address': address, 'unit_budget_ugnot': 25000, 'planned_daily_posts': 72}
                         for _, address in cutoff_budget.ACCOUNTS]}

class FundingTests(unittest.TestCase):
    def test_alerts_if_any_account_would_run_out_before_cutoff(self):
        balances = {address: 3_000_000 for _, address in cutoff_budget.ACCOUNTS}
        balances[cutoff_budget.ACCOUNTS[0][1]] = 1_000_000
        result = cutoff_budget.forecast(profile(), balances, NOW)
        row = result['accounts'][0]
        self.assertEqual(row['state'], 'SHORTFALL')
        self.assertTrue(row['would_run_out_before_cutoff'])
        self.assertEqual((row['projected_cost_ugnot'], row['shortfall_ugnot']), (1_800_000, 1_160_000))
        self.assertTrue(all(row['state'] == 'FUNDED' for row in result['accounts'][1:]))

    def test_distinguishes_projected_coverage_from_the_twenty_percent_reserve(self):
        balances = {address: 2_000_000 for _, address in cutoff_budget.ACCOUNTS}
        for row in cutoff_budget.forecast(profile(), balances, NOW)['accounts']:
            self.assertFalse(row['would_run_out_before_cutoff'])
            self.assertEqual(row['state'], 'LOW_RESERVE')

    def test_cutoff_needs_no_future_posts_and_old_measurements_are_flagged(self):
        balances = {address: 0 for _, address in cutoff_budget.ACCOUNTS}
        result = cutoff_budget.forecast(profile(), balances, schedule.PRIMARY_END)
        self.assertTrue(all(row['state'] == 'FUNDED' and row['remaining_posts'] == 0 for row in result['accounts']))
        result = cutoff_budget.forecast(profile(), balances, NOW+timedelta(hours=49))
        self.assertTrue(result['cost_data_stale'])

    def test_wrong_chain_or_future_or_malformed_costs_are_never_zero_runway(self):
        balances = {address: 3_000_000 for _, address in cutoff_budget.ACCOUNTS}
        for invalid in [{**profile(), 'network': 'gnoland-1'}, {**profile(), 'measured_until': (NOW+timedelta(days=1)).isoformat()}, {**profile(), 'accounts': []}]:
            with self.assertRaises(ValueError): cutoff_budget.forecast(invalid, balances, NOW)

    def test_balance_read_failure_is_unverifiable_and_never_accesses_a_key(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/'profile.json'; path.write_text(json.dumps(profile()))
            with patch.object(cutoff_budget, 'query', side_effect=OSError('RPC timed out')), patch('subprocess.run') as sign:
                result = cutoff_budget.probe(path, NOW)
                self.assertEqual(result['state'], 'UNVERIFIABLE'); sign.assert_not_called()

    def test_receipt_rate_floor_does_not_budget_a_past_demo_outage_into_the_future(self):
        start = NOW-timedelta(hours=48)
        records = [{'caller': address, 'success': True, 'at': NOW.isoformat(), 'gas_fee_ugnot': 25000,
                    'storage_fee_ugnot': 1000, 'storage_refund_ugnot': 500, 'net_cost_ugnot': 25500, 'gas_used': 1234567}
                   for _, address in receipts.ACCOUNTS]
        data = receipts.summarize(records, start, NOW, 100, 43300)
        self.assertEqual(data['heartbeat_daily_floor'], 48)
        self.assertEqual(data['accounts'][0]['planned_daily_posts'], 48)
        self.assertEqual(data['accounts'][-1]['planned_daily_posts'], 72)
        self.assertEqual(data['accounts'][0]['mean_cost_per_success_ugnot'], 25500)

    def test_missing_receipts_refuse_a_made_up_cost(self):
        with self.assertRaisesRegex(ValueError, 'No successful measured posts'):
            receipts.summarize([], NOW-timedelta(days=2), NOW, 100, 43300)

    def test_empty_native_balance_is_zero_and_a_failed_read_does_not_hide_other_shortfalls(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/'profile.json';path.write_text(json.dumps(profile()))
            failed = cutoff_budget.ACCOUNTS[0][1]
            def read(_, address=None):
                # query receives the complete bank path as its first argument.
                if failed in _: raise OSError('unreachable first account')
                return '\"\"'
            with patch.object(cutoff_budget, 'query', side_effect=read):
                result = cutoff_budget.probe(path, NOW)
            self.assertEqual(result['accounts'][0]['state'], 'UNVERIFIABLE')
            self.assertTrue(all(row['state'] == 'SHORTFALL' and row['balance_ugnot'] == 0 for row in result['accounts'][1:]))

class TopupTests(unittest.TestCase):
    def test_unresolved_funding_hash_blocks_demo_signing_on_the_same_account(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root);(path/'transfer.pending.json').write_text('{}')
            args = Namespace(submit=True, reconcile=False, state_dir=path)
            with patch.dict('os.environ', {'GITHUB_ACTIONS': 'false'}), patch.object(demo, 'TOPUP_STATE', path), patch.object(demo, 'rpc_read') as read, patch.object(demo, 'prepare_signed') as sign:
                with self.assertRaisesRegex(demo.Refused, 'funding transfer is unresolved'):
                    demo.refresh(args, {})
                sign.assert_not_called();read.assert_not_called()

    def test_dry_plan_never_reads_keys_or_balances_or_signs(self):
        with patch('sys.argv', ['topup.py', '1', '--amount-ugnot', '116000000']), patch.object(topup.cutoff_budget, 'probe') as probe, patch.object(topup, 'prepare_document') as sign, patch('sys.stdout', new=io.StringIO()) as output:
            topup.main();probe.assert_not_called();sign.assert_not_called()
            self.assertIn('116000000ugnot', output.getvalue())
            self.assertIn('onyx-1', output.getvalue())

    def test_ci_refuses_before_any_local_key_or_signing_access(self):
        with patch('sys.argv', ['topup.py', '1', '--amount-ugnot', '116000000', '--submit']), patch.dict('os.environ', {'GITHUB_ACTIONS': 'true'}), patch.object(topup, 'prepare_document') as sign, patch('sys.stdout', new=io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, 'local only'): topup.main()
            sign.assert_not_called()

    def test_native_transfer_plan_cannot_select_mainnet_or_imara_protocol(self):
        args = Namespace(gnokey='gnokey', keybase=Path('/tmp/fixture'), amount_ugnot=116000000)
        command = topup.command(args, topup.bot.KEYS[0][1])
        self.assertEqual(command[command.index('-chainid')+1], 'onyx-1')
        self.assertEqual(command[command.index('-gas-fee')+1], '25000ugnot')
        self.assertNotIn('-pkgpath', command)
        self.assertNotIn('https://rpc.gno.land:443', command)

class ReceiptRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.raw = b'opaque public transaction fixture'
        self.tx_hash = base64.b64encode(hashlib.sha256(self.raw).digest()).decode()
        self.block = {'result': {'block': {'data': {'txs': [base64.b64encode(self.raw).decode()]}}}}
        self.results = {'result': {'results': {'deliver_tx': [{'ResponseBase': {}}]}}}

    def test_known_height_verifies_the_exact_hash_without_relying_on_the_indexer(self):
        with tempfile.TemporaryDirectory() as root, patch.object(receipts, 'indexed') as indexer, patch.object(receipts, 'read_block', return_value=self.block), patch.object(receipts, 'fetch', return_value=self.results), patch.object(receipts, 'verify', return_value={'success': True}) as verify:
            result = receipts.receipt_for_hash(self.tx_hash, Path(root), known_height=101)
            self.assertTrue(result['success']);indexer.assert_not_called()
            self.assertEqual(verify.call_args.args[0]['hash'], self.tx_hash)

    def test_indexer_outage_falls_back_to_bounded_public_blocks_without_signing(self):
        headers = [{'chain_id': 'onyx-1', 'height': str(n), 'num_txs': '1' if n == 101 else '0'} for n in (100, 101)]
        with tempfile.TemporaryDirectory() as root, patch.object(receipts, 'indexed', side_effect=OSError('indexer down')), patch.object(receipts, 'status', return_value={'sync_info': {'latest_block_height': '101'}}), patch.object(receipts, 'fetch', side_effect=[{'result': {'block_metas': [{'header': h} for h in headers]}}, self.results]), patch.object(receipts, 'read_block', return_value=self.block) as blocks, patch.object(receipts, 'verify', return_value={'success': True}), patch('subprocess.run') as sign:
            self.assertTrue(receipts.receipt_for_hash(self.tx_hash, Path(root), before_height=100)['success'])
            self.assertEqual(blocks.call_args.args[0], 101);sign.assert_not_called()

    def test_unknown_hash_never_becomes_a_confirmed_receipt(self):
        with tempfile.TemporaryDirectory() as root, patch.object(receipts, 'read_block', return_value=self.block), patch.object(receipts, 'verify') as verify:
            self.assertIsNone(receipts.receipt_for_hash(base64.b64encode(b'x'*32).decode(), Path(root), known_height=101))
            verify.assert_not_called()

    def test_old_unresolved_intents_require_explicit_reconciliation_instead_of_an_unbounded_scan(self):
        with tempfile.TemporaryDirectory() as root, patch.object(receipts, 'indexed', return_value={'getTransactions': None}), patch.object(receipts, 'status', return_value={'sync_info': {'latest_block_height': '2000'}}), patch.object(receipts, 'fetch') as read:
            with self.assertRaisesRegex(ValueError, '1500-block bound'):
                receipts.receipt_for_hash(self.tx_hash, Path(root), before_height=100)
            read.assert_not_called()

    def test_incomplete_or_wrong_chain_block_ranges_refuse_reconciliation(self):
        for headers in [[], [{'chain_id': 'gnoland-1', 'height': '100', 'num_txs': '1'}]]:
            with tempfile.TemporaryDirectory() as root, patch.object(receipts, 'indexed', return_value={'getTransactions': None}), patch.object(receipts, 'status', return_value={'sync_info': {'latest_block_height': '100'}}), patch.object(receipts, 'fetch', return_value={'result': {'block_metas': [{'header': h} for h in headers]}}):
                with self.assertRaisesRegex(ValueError, 'Incomplete/wrong-chain'):
                    receipts.receipt_for_hash(self.tx_hash, Path(root), before_height=100)

class SignedDemoTests(unittest.TestCase):
    def setUp(self):
        local = patch.dict('os.environ', {'GITHUB_ACTIONS': 'false'});local.start();self.addCleanup(local.stop)

    def setup_case(self, root, mutate=None, failed_phase=None, bad_proof=False):
        args = Namespace(gnokey='gnokey', state_dir=Path(root), keybase=Path(root)/'keys')
        calls = []
        document = {'msg': [{'@type': '/vm.m_call', 'caller': demo.ADDRESS, 'send': '',
                            'max_deposit': '10000ugnot', 'pkg_path': demo.REALM,
                            'func': 'SetDemoPrice', 'args': ['100000000']}],
                    'fee': {'gas_wanted': '20000000', 'gas_fee': '25000ugnot'}, 'signatures': None, 'memo': ''}
        if mutate: mutate(document)
        def run(command, **kwargs):
            phase = command[1] if command[0] == 'gnokey' else 'hash'
            calls.append((phase, command, kwargs))
            if phase == failed_phase: return subprocess.CompletedProcess(command, 1, 'failure with no broadcast')
            if phase == 'maketx':
                self.assertIn('-broadcast=false', command)
                self.assertNotIn('input', kwargs)
                return subprocess.CompletedProcess(command, 0, json.dumps(document))
            if phase == 'sign':
                self.assertEqual(kwargs['input'], 'private-invalid-fixture\n')
                self.assertEqual(command[command.index('-chainid')+1], 'onyx-1')
                path = Path(command[command.index('-tx-path')+1]); signed = json.loads(path.read_text())
                signed['signatures'] = ['public-test-signature'];path.write_text(json.dumps(signed))
                return subprocess.CompletedProcess(command, 0, '')
            if phase == 'hash':
                proof = {'chain': 'gnoland-1' if bad_proof else 'onyx-1', 'signer': demo.ADDRESS,
                         'account_number': 1, 'account_sequence': 2, 'signature_verified': True, 'hash_base64': 'A'*43+'='}
                return subprocess.CompletedProcess(command, 0, json.dumps(proof))
            raise AssertionError('Preparation must not broadcast')
        return args, calls, run

    def prepare(self, args, record, run):
        with patch.object(demo, 'query', return_value=json.dumps({'BaseAccount': {'address': demo.ADDRESS, 'account_number': '1', 'sequence': '2'}})), patch.object(demo, 'chain_status'):
            return demo_tx.prepare(args, record, 'private-invalid-fixture', run)

    def test_exact_document_is_signed_offline_and_hash_is_known_before_broadcast(self):
        with tempfile.TemporaryDirectory() as root:
            args, calls, run = self.setup_case(root);record = {}
            command = self.prepare(args, record, run)
            self.assertEqual([phase for phase, _, _ in calls], ['maketx', 'sign', 'hash'])
            self.assertEqual(command[1], 'broadcast')
            self.assertEqual(record['account_sequence'], 2)
            self.assertEqual(record['tx_hash'], 'A'*43+'=')
            self.assertEqual(Path(record['signed_document']).stat().st_mode & 0o777, 0o600)
            self.assertNotIn('private-invalid-fixture', json.dumps(record))

    def test_altered_amount_or_fee_never_reaches_signing(self):
        for mutate in [lambda doc: doc['msg'][0].update(args=['999']), lambda doc: doc['fee'].update(gas_fee='999999ugnot')]:
            with tempfile.TemporaryDirectory() as root:
                args, calls, run = self.setup_case(root, mutate)
                with self.assertRaisesRegex(demo.Refused, 'differs'): self.prepare(args, {}, run)
                self.assertEqual([phase for phase, _, _ in calls], ['maketx'])

    def test_failed_preparation_signing_or_hash_never_broadcasts(self):
        for phase in ['maketx', 'sign', 'hash']:
            with tempfile.TemporaryDirectory() as root:
                args, calls, run = self.setup_case(root, failed_phase=phase)
                with self.assertRaises(demo.Refused): self.prepare(args, {}, run)
                self.assertNotIn('broadcast', [call[0] for call in calls])
                self.assertFalse((Path(root)/'pending.json').exists())

    def test_mainnet_hash_proof_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            args, calls, run = self.setup_case(root, bad_proof=True)
            with self.assertRaisesRegex(demo.Refused, 'identity'): self.prepare(args, {}, run)
            self.assertNotIn('broadcast', [call[0] for call in calls])

    def test_confirmed_pending_hash_is_reconciled_without_another_signature(self):
        with tempfile.TemporaryDirectory() as root:
            pending = Path(root)/'pending.json'
            pending.write_text(json.dumps({'tx_hash': 'A'*43+'=', 'before_height': 100}))
            receipt = {'hash_hex': 'a'*64, 'caller': demo.ADDRESS, 'realm': demo.REALM,
                       'func': 'SetDemoPrice', 'args': ['100000000'], 'success': True}
            with patch.object(receipts, 'receipt_for_hash', return_value=receipt), patch.object(demo, 'price') as price, patch('subprocess.run') as sign:
                record = {};demo.reconcile(pending, record)
                self.assertIn('receipt confirmed', record['state'])
                self.assertFalse(pending.exists()); price.assert_not_called(); sign.assert_not_called()

    def test_definite_failed_receipt_is_archived_and_reported_without_resubmission(self):
        with tempfile.TemporaryDirectory() as root:
            pending = Path(root)/'pending.json';pending.write_text(json.dumps({'tx_hash': 'A'*43+'='}))
            receipt = {'hash_hex': 'a'*64, 'caller': demo.ADDRESS, 'realm': demo.REALM,
                       'func': 'SetDemoPrice', 'args': ['100000000'], 'success': False}
            with patch.object(receipts, 'receipt_for_hash', return_value=receipt), patch('subprocess.run') as sign:
                with self.assertRaisesRegex(demo.Refused, 'failed on chain'): demo.reconcile(pending, {})
                self.assertFalse(pending.exists()); sign.assert_not_called()

    def test_wrong_transaction_hash_content_cannot_clear_a_pending_intent(self):
        with tempfile.TemporaryDirectory() as root:
            pending = Path(root)/'pending.json';pending.write_text(json.dumps({'tx_hash': 'A'*43+'='}))
            receipt = {'caller': demo.ADDRESS, 'realm': 'gno.land/r/another/realm',
                       'func': 'SetDemoPrice', 'args': ['100000000'], 'success': True}
            with patch.object(receipts, 'receipt_for_hash', return_value=receipt):
                with self.assertRaisesRegex(demo.Refused, 'not the approved'): demo.reconcile(pending, {})
                self.assertTrue(pending.exists())

    def test_fresh_price_cannot_clear_an_unconfirmed_known_hash(self):
        with tempfile.TemporaryDirectory() as root:
            pending = Path(root)/'pending.json';pending.write_text(json.dumps({'tx_hash': 'A'*43+'='}))
            with patch.object(receipts, 'receipt_for_hash', return_value=None), patch.object(demo, 'price') as price, patch('subprocess.run') as sign:
                with self.assertRaisesRegex(demo.Refused, 'not confirmed yet'): demo.reconcile(pending, {})
                self.assertTrue(pending.exists());price.assert_not_called();sign.assert_not_called()

if __name__ == '__main__': unittest.main()
