from decimal import Decimal
import io
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

import bot
import run_ci
import schedule
from datetime import datetime, timezone

def setUpModule():
    global clock
    clock = patch.object(schedule, "utcnow", return_value=datetime(2026, 12, 12, tzinfo=timezone.utc))
    clock.start()

def tearDownModule():
    clock.stop()

class MarketTests(unittest.TestCase):
    def quote(self, source, price, age=0):
        return bot.Quote(source, Decimal(price), Decimal(str(time.time() - age)), 'https://public.example')

    def test_median_has_exact_decimal_conversion_and_rounds_down(self):
        quotes = [self.quote('a', '0.03777601'), self.quote('b', '0.03776713431230976')]
        median, fixed = bot.consensus(quotes, time.time())
        self.assertEqual(median, Decimal('0.03777157215615488'))
        self.assertEqual(fixed, 3777157)
        median, fixed = bot.consensus(quotes + [self.quote('c', '0.03777')], time.time())
        self.assertEqual((median, fixed), (Decimal('0.03777'), 3777000))

    def test_requires_two_distinct_sources(self):
        for quotes in ([], [self.quote('a', '1')], [self.quote('a', '1'), self.quote('a', '1')]):
            with self.assertRaises(bot.Refused):
                bot.consensus(quotes, time.time())

    def test_three_percent_from_median_is_inclusive(self):
        qs = [self.quote('a', '.97'), self.quote('b', '1'), self.quote('c', '1.03')]
        self.assertEqual(bot.consensus(qs, time.time()), (Decimal('1'), 100000000))
        qs[-1] = self.quote('c', '1.030000001')
        self.assertEqual([q.source for q in bot.filter_quotes(qs)[2]], ['c'])

    def test_one_outlier_is_dropped_and_two_agreeing_sources_publish(self):
        qs = [self.quote('a', '1'), self.quote('b', '1.01'), self.quote('c', '2')]
        self.assertEqual(bot.consensus(qs, time.time()), (Decimal('1.005'), 100500000))
        self.assertEqual([q.source for q in bot.filter_quotes(qs)[2]], ['c'])

    def test_two_way_split_is_refused(self):
        for values in [('1', '2'), ('1', '1', '2', '2')]:
            with self.assertRaisesRegex(bot.Refused, 'split refused'):
                bot.consensus([self.quote(str(i), p) for i, p in enumerate(values)], time.time())

    def test_source_down_still_allows_two_fresh_agreeing_sources_and_logs_failure(self):
        def fail():
            raise OSError('provider down')
        output = io.StringIO()
        with patch('sys.stdout', output):
            _, median, _ = bot.collect({'a': lambda: self.quote('a', '1'),
                                       'b': lambda: self.quote('b', '1.01'), 'c': fail})
        self.assertEqual(median, Decimal('1.005'))
        self.assertIn('provider down', output.getvalue())
        self.assertIn('source_filter', output.getvalue())

    def test_stale_future_nonfinite_and_out_of_range_prices_are_refused(self):
        for q in (self.quote('b', '1', 301), self.quote('b', '1', -31),
                  self.quote('b', 'NaN'), self.quote('b', 'Infinity'), self.quote('b', '0')):
            with self.assertRaises(bot.Refused):
                bot.consensus([self.quote('a', '1'), q], time.time())
        for value in ('0.00001', '10001'):
            with self.assertRaisesRegex(bot.Refused, 'sane range'):
                bot.consensus([self.quote('a', value), self.quote('b', value)], time.time())
        for value in (True, 0.037, None, '-1'):
            with self.assertRaises(bot.Refused):
                bot.number(value)

    def test_coingecko_checks_actual_asset_and_official_homepage(self):
        metadata = {'id': 'gno-land', 'symbol': 'gnot', 'name': 'Gno.land',
                    'links': {'homepage': ['https://gno.land/']}}
        def fetch(url):
            return metadata if '/coins/' in url else {'gno-land': {'usd': Decimal('.037'), 'last_updated_at': int(time.time())}}
        self.assertEqual(bot.coingecko(fetch).usd, Decimal('.037'))
        metadata['symbol'] = 'gno'
        with self.assertRaisesRegex(bot.Refused, 'identity'):
            bot.coingecko(fetch)

    def test_coinmarketcap_checks_identity_status_and_source_update_time(self):
        data = {'id': 40890, 'slug': 'gno-land', 'symbol': 'GNOT', 'name': 'Gno.land',
                'status': 'active', 'urls': {'website': ['https://gno.land/']},
                'latestUpdateTime': '2026-12-09T00:42:48.186Z', 'statistics': {'price': Decimal('.037')}}
        fetch = lambda _: {'data': data, 'status': {'error_code': '0'}}
        quote = bot.coinmarketcap(fetch)
        self.assertEqual(quote.updated_at, Decimal('1796776968.186'))
        self.assertEqual(quote.usd, Decimal('.037'))
        data['id'] = 1659
        with self.assertRaisesRegex(bot.Refused, 'identity'):
            bot.coinmarketcap(fetch)

    def test_kraken_refuses_wrong_pair_and_uses_trade_timestamp(self):
        meta = {'wsname': 'GNOT/USD', 'altname': 'GNOTUSD', 'base': 'GNOT', 'quote': 'ZUSD', 'status': 'online'}
        def fetch(url):
            if 'AssetPairs' in url:
                return {'error': [], 'result': {'GNOTUSD': meta}}
            return {'error': [], 'result': {'GNOTUSD': [['.037', '1', Decimal('1796776968.186')]], 'last': '0'}}
        self.assertEqual(bot.kraken(fetch).updated_at, Decimal('1796776968.186'))
        meta['base'] = 'GNO'
        with self.assertRaisesRegex(bot.Refused, 'identity'):
            bot.kraken(fetch)

    def test_source_failure_never_reuses_a_previous_quote(self):
        good = lambda: self.quote('a', '1')
        def fail():
            raise OSError('network unavailable')
        with patch('sys.stdout', new=io.StringIO()):
            with self.assertRaisesRegex(bot.Refused, 'two distinct'):
                bot.collect({'a': good, 'b': fail})
            with self.assertRaisesRegex(bot.Refused, 'two distinct'):
                bot.collect({'a': fail, 'b': fail})

    def test_submission_is_not_attempted_without_a_market_quorum(self):
        with patch.object(bot, 'preflight'), patch.object(bot, 'collect', side_effect=bot.Refused('one source')), \
             patch.object(bot, 'submit') as submit, patch('sys.stdout', new=io.StringIO()):
            self.assertEqual(bot.main(['--submit']), 1)
            submit.assert_not_called()

    def test_expired_in_memory_batch_never_signs(self):
        with patch.object(bot.subprocess, 'run') as run:
            with self.assertRaisesRegex(bot.Refused, 'expired'):
                bot.submit('gnokey', Path('/tmp/keybase'), {}, [], 1, time.monotonic() - 121)
            run.assert_not_called()

    def test_one_failed_transaction_stops_without_retry_or_later_submissions(self):
        quotes = [self.quote('a', '1'), self.quote('b', '1')]
        passwords = {k: 'private-fixture-' + k for k, _ in bot.KEYS}
        result = subprocess.CompletedProcess([], 1, stdout='fail ' + next(iter(passwords.values())))
        output = io.StringIO()
        with patch.object(bot.subprocess, 'run', return_value=result) as run, patch('sys.stdout', output):
            with self.assertRaises(bot.Refused):
                bot.submit('gnokey', Path('/tmp/keybase'), passwords, quotes, 100000000, time.monotonic())
            self.assertEqual(run.call_count, 1)
        self.assertNotIn(next(iter(passwords.values())), output.getvalue())

class EphemeralKeyTests(unittest.TestCase):
    def mnemonic_fixtures(self):
        # Deliberately invalid BIP39 fixtures; never usable as real wallet secrets.
        return ['fixture-' + str(i) + ' ' + ' '.join(['invalidword'] * 23) for i in range(3)]

    def test_cleanup_and_redaction_on_success_and_bot_failure(self):
        for returncode in (0, 1):
            with self.subTest(returncode=returncode), tempfile.TemporaryDirectory() as parent:
                workdir = Path(parent) / 'ephemeral'
                mnemonics = self.mnemonic_fixtures()
                calls = []
                def run(command, **kwargs):
                    calls.append(command)
                    self.assertFalse(any(k.startswith('IMARA_ATTESTER_') for k in kwargs['env']))
                    if command[1] == 'add':
                        name = command[-1]
                        address = dict(bot.KEYS)[name]
                        return subprocess.CompletedProcess(command, 0, f'* {name} (local) - addr: {address} pub: fixture')
                    for p in (workdir / 'passwords').iterdir():
                        self.assertEqual(p.stat().st_mode & 0o777, 0o600)
                    return subprocess.CompletedProcess(command, returncode, mnemonics[0] + '\npublic result\n')
                output = io.StringIO()
                with patch('sys.stdout', output):
                    self.assertEqual(run_ci.execute('gnokey', workdir, mnemonics, run), returncode)
                self.assertEqual(len(calls), 4)
                self.assertFalse(workdir.exists())
                self.assertNotIn(mnemonics[0], output.getvalue())
                self.assertIn('public result', output.getvalue())

    def test_wrong_mnemonic_address_cleans_up_and_never_starts_bot(self):
        with tempfile.TemporaryDirectory() as parent:
            workdir = Path(parent) / 'ephemeral'
            calls = []
            def run(command, **kwargs):
                calls.append(command)
                return subprocess.CompletedProcess(command, 0, 'wrong address')
            with self.assertRaisesRegex(RuntimeError, 'wrong address'):
                run_ci.execute('gnokey', workdir, self.mnemonic_fixtures(), run)
            self.assertFalse(workdir.exists())
            self.assertEqual(len(calls), 1)

    def test_refuses_existing_workdir_without_deleting_it(self):
        with tempfile.TemporaryDirectory() as parent:
            with self.assertRaises(FileExistsError):
                run_ci.execute('gnokey', Path(parent), self.mnemonic_fixtures())
            self.assertTrue(Path(parent).exists())


class R0RunwayTests(unittest.TestCase):
    def test_R0_warns_below_one_day(self):
        minimum = (bot.SUBMISSION_FEE + bot.STORAGE_ALLOWANCE) * bot.RUNS_PER_DAY * bot.MIN_RUNWAY_DAYS
        self.assertEqual(bot.require_runway(minimum, 'attester'), 1)
        for balance in (0, minimum - 1):
            with self.assertRaisesRegex(bot.Refused, 'LOW GAS RUNWAY'):
                bot.require_runway(balance, 'attester')

    def test_R0_checks_all_three_and_refuses_unreadable_balances(self):
        minimum = (bot.SUBMISSION_FEE + bot.STORAGE_ALLOWANCE) * bot.RUNS_PER_DAY * bot.MIN_RUNWAY_DAYS
        good = subprocess.CompletedProcess([], 0, f'data: {minimum}ugnot')
        low = subprocess.CompletedProcess([], 0, f'data: {minimum-1}ugnot')
        with patch.object(bot.subprocess, 'run', side_effect=[good, good, low]) as run, patch('sys.stdout', new=io.StringIO()):
            with self.assertRaisesRegex(bot.Refused, 'imara-attester-3: LOW'):
                bot.check_runways('gnokey', Path('/tmp/keys'))
            self.assertEqual(run.call_count, 3)
        for result in (subprocess.CompletedProcess([], 1, ''), subprocess.CompletedProcess([], 0, 'unavailable')):
            with patch.object(bot.subprocess, 'run', return_value=result):
                with self.assertRaises(bot.Refused):
                    bot.check_runways('gnokey', Path('/tmp/keys'))

class R0AvailabilityTests(unittest.TestCase):
    def test_R0_low_runway_submits_and_verifies_then_fails_loudly(self):
        output = io.StringIO()
        with patch.object(bot, 'preflight', return_value={'imara-attester-2': 1000000}), \
             patch.object(bot, 'collect', return_value=([], None, 3770000)), \
             patch.object(bot, 'load_passwords', return_value={}), \
             patch.object(bot, 'submit') as submit, patch.object(bot, 'verify') as verify, \
             patch('sys.stdout', output):
            self.assertEqual(bot.main(['--submit']), 1)
            submit.assert_called_once()
            verify.assert_called_once_with(3770000)
        self.assertIn('fresh quorum submitted', output.getvalue())

    def test_R0_allow_low_never_blocks_another_attester(self):
        good = subprocess.CompletedProcess([], 0, 'data: 1ugnot')
        with patch.object(bot.subprocess, 'run', return_value=good), patch('sys.stdout', new=io.StringIO()):
            self.assertEqual(bot.check_runways('gnokey', Path('/tmp/keys'), allow_low=True), {name: 1 for name, _ in bot.KEYS})

    def test_R0_only_unfunded_key_is_skipped_and_storage_is_capped_to_balance(self):
        quotes = [bot.Quote(source, Decimal('1'), Decimal(str(time.time())), 'https://public.example') for source in ('a', 'b')]
        passwords = {name: 'fixture-private-' + name for name, _ in bot.KEYS}
        balances = {name: 400000 for name, _ in bot.KEYS}
        balances[bot.KEYS[1][0]] = 0
        good = subprocess.CompletedProcess([], 0, 'OK!\nTX HASH: fixture-hash')
        with patch.object(bot.subprocess, 'run', return_value=good) as run, patch('sys.stdout', new=io.StringIO()):
            bot.submit('gnokey', Path('/tmp/keys'), passwords, quotes, 100000000, time.monotonic(), balances=balances)
            self.assertEqual(run.call_count, 2)
            for call in run.call_args_list:
                command = call.args[0]
                self.assertEqual(command[command.index('-max-deposit')+1], '375000ugnot')
            self.assertEqual([c.args[0][-1] for c in run.call_args_list], [bot.KEYS[0][0], bot.KEYS[2][0]])

    def test_R0_actual_storage_shortfall_continues_without_retrying_key(self):
        quotes = [bot.Quote(source, Decimal('1'), Decimal(str(time.time())), 'https://public.example') for source in ('a', 'b')]
        passwords = {name: 'fixture-private-' + name for name, _ in bot.KEYS}
        short = subprocess.CompletedProcess([], 1, 'not enough deposit to cover the storage usage')
        good = subprocess.CompletedProcess([], 0, 'OK!\nTX HASH: fixture-hash')
        with patch.object(bot.subprocess, 'run', side_effect=[short, good, good]) as run, patch('sys.stdout', new=io.StringIO()):
            bot.submit('gnokey', Path('/tmp/keys'), passwords, quotes, 100000000, time.monotonic())
            self.assertEqual([c.args[0][-1] for c in run.call_args_list], [name for name, _ in bot.KEYS])

    def test_R0_confirmed_funding_failure_does_not_block_other_keys(self):
        quotes = [bot.Quote(source, Decimal('1'), Decimal(str(time.time())), 'https://public.example') for source in ('a', 'b')]
        passwords = {name: 'fixture-private-' + name for name, _ in bot.KEYS}
        short = subprocess.CompletedProcess([], 1, 'insufficient account funds\nTX HASH: confirmed-failure-fixture')
        good = subprocess.CompletedProcess([], 0, 'OK!\nTX HASH: fixture-hash')
        with patch.object(bot.subprocess, 'run', side_effect=[short, good, good]) as run, patch('sys.stdout', new=io.StringIO()):
            bot.submit('gnokey', Path('/tmp/keys'), passwords, quotes, 100000000, time.monotonic())
            self.assertEqual([c.args[0][-1] for c in run.call_args_list], [name for name, _ in bot.KEYS])

class R0EmptyBalanceTests(unittest.TestCase):
    def test_R0_empty_bank_balance_is_zero_and_does_not_block_other_keys(self):
        empty = subprocess.CompletedProcess([], 0, 'height: 0\ndata: ""')
        with patch.object(bot.subprocess, 'run', return_value=empty), patch('sys.stdout', new=io.StringIO()):
            self.assertEqual(bot.check_runways('gnokey', Path('/tmp/keys'), allow_low=True), {name: 0 for name, _ in bot.KEYS})

if __name__ == '__main__':
    unittest.main()
