import io
import base64
import json
from pathlib import Path
import subprocess
import threading
import unittest
from unittest.mock import call, patch
from urllib.error import URLError

import bot


class RPCReadTests(unittest.TestCase):
    def test_bank_coin_decode_distinguishes_zero_valid_and_failed_reads(self):
        def reply(value):
            return {'result': {'response': {'ResponseBase': {
                'Data': base64.b64encode(json.dumps(value).encode()).decode()}}}}
        for value, expected in [('', 0), ('143125000ugnot', 143125000),
                                ('10foo,22ugnot', 22), ('10foo', 0)]:
            with patch.object(bot, 'rpc_read', return_value=reply(value)):
                self.assertEqual(bot.read_bank_balance('public-fixture'), expected)
        for value in [None, 0, 'unavailable', '1ugnot,2ugnot']:
            with patch.object(bot, 'rpc_read', return_value=reply(value)):
                with self.assertRaises(bot.Refused):
                    bot.read_bank_balance('public-fixture')
        with patch.object(bot, 'rpc_read', return_value={
                'result': {'response': {'ResponseBase': {'Error': 'unreachable'}}}}):
            with self.assertRaisesRegex(bot.Refused, 'bank query failed'):
                bot.read_bank_balance('public-fixture')

    def test_all_three_bank_reads_start_concurrently_without_cli_network_reads(self):
        barrier = threading.Barrier(3, timeout=5)
        def balance(address):
            barrier.wait()
            return 143125000
        with patch.object(bot, 'read_bank_balance', side_effect=balance), \
             patch.object(bot.subprocess, 'run') as run, patch('sys.stdout', new=io.StringIO()):
            values = bot.check_runways('gnokey', Path('/tmp/fixture'))
            self.assertEqual(values, {name: 143125000 for name, _ in bot.KEYS})
            run.assert_not_called()

    def test_read_timeout_and_connection_failure_retry_with_backoff(self):
        result = {'result': {'node_info': {'network': 'onyx-1'}}}
        with patch.object(bot, 'fetch_json', side_effect=[TimeoutError('read timed out'),
                                                         URLError('connection reset'), result]) as fetch, \
             patch.object(bot.time, 'sleep') as sleep, patch('sys.stdout', new=io.StringIO()):
            self.assertEqual(bot.rpc_read('/status', 'chain status'), result)
            self.assertEqual(fetch.call_args_list, [call(bot.RPC + '/status')] * 3)
            self.assertEqual(sleep.call_args_list, [call(1), call(2)])

    def test_permanent_read_failure_stops_after_three_attempts_without_broadcast(self):
        with patch.object(bot, 'fetch_json', side_effect=TimeoutError('read timed out')) as fetch, \
             patch.object(bot.time, 'sleep') as sleep, patch.object(bot.subprocess, 'run') as run, \
             patch('sys.stdout', new=io.StringIO()):
            with self.assertRaisesRegex(bot.Refused, 'GetParams.*three attempts'):
                bot.rpc_query('GetParams()')
            self.assertEqual(fetch.call_count, 3)
            self.assertEqual(sleep.call_args_list, [call(1), call(2)])
            run.assert_not_called()

    def test_chain_error_is_refused_without_reinterpreting_it_as_a_price(self):
        result = {'result': {'response': {'ResponseBase': {'Error': 'realm unavailable'}}}}
        with patch.object(bot, 'fetch_json', return_value=result) as fetch, \
             patch.object(bot.time, 'sleep') as sleep:
            with self.assertRaisesRegex(bot.Refused, 'Clarion query failed'):
                bot.rpc_query('GetPrice("GNOT/USD")')
            fetch.assert_called_once()
            sleep.assert_not_called()

    def test_status_params_and_all_three_attester_reads_start_concurrently(self):
        barrier = threading.Barrier(5, timeout=5)
        params = '\n'.join(f'({n} int64)' for n in (900, 3, 10000000, 1000, 5000, 2000,
                                                    0, 0, 0, 0, 0, 0, 0)) + '\n(false bool)'
        def read(path, label):
            barrier.wait()
            self.assertEqual(path, '/status')
            return {'result': {'node_info': {'network': 'onyx-1'},
                               'sync_info': {'catching_up': False}}}
        def query(expression):
            barrier.wait()
            if expression == 'GetParams()':
                return params
            self.assertTrue(expression.startswith('GetAttester('))
            return '(10000000 int64)\n(0 int64)\n(0 int64)\n(0 int64)\n(true bool)'
        listing = '\n'.join(f'{name} (local) - addr: {address} pub: fixture' for name, address in bot.KEYS)
        balances = {name: 143125000 for name, _ in bot.KEYS}
        with patch.object(bot, 'rpc_read', side_effect=read), \
             patch.object(bot, 'rpc_query', side_effect=query) as rpc_query, \
             patch.object(bot.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, listing)), \
             patch.object(bot, 'check_runways', return_value=balances), patch('sys.stdout', new=io.StringIO()):
            self.assertEqual(bot.preflight('gnokey', Path('/tmp/fixture')), balances)
            self.assertEqual(rpc_query.call_count, 4)
