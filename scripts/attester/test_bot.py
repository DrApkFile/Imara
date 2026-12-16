from decimal import Decimal
import io
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

import bot
from posting import Sample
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
        good, low = minimum, minimum - 1
        values = {address: (low if name.endswith('3') else good) for name, address in bot.KEYS}
        with patch.object(bot, 'read_bank_balance', side_effect=values.__getitem__) as run, patch('sys.stdout', new=io.StringIO()):
            with self.assertRaisesRegex(bot.Refused, 'imara-attester-3: LOW'):
                bot.check_runways('gnokey', Path('/tmp/keys'))
            self.assertEqual(run.call_count, 3)
        for error in (bot.Refused('query failed'), bot.Refused('invalid bank response')):
            with patch.object(bot, 'read_bank_balance', side_effect=error):
                with self.assertRaises(bot.Refused):
                    bot.check_runways('gnokey', Path('/tmp/keys'))

class R0AvailabilityTests(unittest.TestCase):
    def test_R0_low_runway_submits_and_verifies_then_warns_without_failing_the_run(self):
        output = io.StringIO()
        with patch.object(bot, 'preflight', return_value={'imara-attester-2': 1000000}), \
             patch.object(bot, 'collect', return_value=([], None, 3770000)), \
             patch.object(bot, 'read_posting_state', return_value=(100, {})), \
             patch.object(bot, 'load_passwords', return_value={}), \
             patch.object(bot, 'submit') as submit, patch.object(bot, 'verify') as verify, \
             patch('sys.stdout', output):
            self.assertEqual(bot.main(['--submit']), 0)
            submit.assert_called_once()
            self.assertEqual(verify.call_args.args, (3770000,))
        self.assertIn('fresh quorum submitted', output.getvalue())
        self.assertIn('::warning title=Low attester gas::', output.getvalue())

    def test_R0_low_runway_still_fails_when_verification_fails(self):
        with patch.object(bot, 'preflight', return_value={'imara-attester-2': 1000000}), \
             patch.object(bot, 'collect', return_value=([], None, 3770000)), \
             patch.object(bot, 'read_posting_state', return_value=(100, {})), \
             patch.object(bot, 'load_passwords', return_value={}), patch.object(bot, 'submit'), \
             patch.object(bot, 'verify', side_effect=bot.Refused('missing attestation')), \
             patch('sys.stdout', new=io.StringIO()):
            self.assertEqual(bot.main(['--submit']), 1)

    def test_R0_allow_low_never_blocks_another_attester(self):
        with patch.object(bot, 'read_bank_balance', return_value=1), patch('sys.stdout', new=io.StringIO()):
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
                self.assertEqual(command[command.index('-max-deposit')+1], '350000ugnot')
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

class SourceRetryTests(unittest.TestCase):
    def http_error(self, code, retry_after=None):
        from email.message import Message
        headers = Message()
        if retry_after is not None:
            headers['Retry-After'] = retry_after
        return bot.HTTPError('https://public.example', code, 'fixture', headers, None)

    def test_rate_limited_source_is_asked_again_and_the_fresh_answer_is_used(self):
        answers = [self.http_error(429, '3'), {'ok': True}]
        def fetch(url):
            answer = answers.pop(0)
            if isinstance(answer, Exception):
                raise answer
            return answer
        waits = []
        with patch('sys.stdout', new=io.StringIO()) as output:
            self.assertEqual(bot.fetch_source_json('https://public.example', fetch, waits.append), {'ok': True})
        self.assertEqual(waits, [3])
        self.assertIn('source_retry', output.getvalue())

    def test_retry_wait_is_capped_and_gives_up_after_three_attempts(self):
        calls, waits = [], []
        def fetch(url):
            calls.append(url)
            raise self.http_error(429, '600')
        with patch('sys.stdout', new=io.StringIO()):
            with self.assertRaises(bot.HTTPError):
                bot.fetch_source_json('https://public.example', fetch, waits.append)
        self.assertEqual(len(calls), bot.SOURCE_ATTEMPTS)
        self.assertEqual(waits, [bot.SOURCE_MAX_WAIT] * (bot.SOURCE_ATTEMPTS - 1))

    def test_server_errors_and_timeouts_retry_but_client_errors_and_bad_data_do_not(self):
        self.assertTrue(bot.transient_source_error(self.http_error(503)))
        self.assertTrue(bot.transient_source_error(bot.URLError('timed out')))
        self.assertTrue(bot.transient_source_error(TimeoutError()))
        self.assertFalse(bot.transient_source_error(self.http_error(404)))
        self.assertFalse(bot.transient_source_error(bot.Refused('identity mismatch')))
        calls = []
        def fetch(url):
            calls.append(url)
            raise self.http_error(404)
        with self.assertRaises(bot.HTTPError):
            bot.fetch_source_json('https://public.example', fetch, lambda _: None)
        self.assertEqual(len(calls), 1)

    def test_retry_never_relaxes_the_two_source_rule(self):
        good = lambda: bot.Quote('a', Decimal('1'), Decimal(str(time.time())), 'https://public.example')
        def rate_limited():
            raise self.http_error(429)
        with patch('sys.stdout', new=io.StringIO()):
            with self.assertRaisesRegex(bot.Refused, 'two distinct'):
                bot.collect({'a': good, 'b': rate_limited})

    def test_all_three_sources_use_the_retrying_fetch_by_default(self):
        for source in (bot.coingecko, bot.coinmarketcap, bot.kraken):
            self.assertIs(source.__defaults__[0], bot.fetch_source_json)


class UncertainBroadcastTests(unittest.TestCase):
    TIMEOUT = ('Enter password.\n--= Error =--\nData: RPC error -32603 - Internal error: request timeout\n'
               'Msg Traces:\n    0  broadcast.go:174 - broadcasting bytes\n--= /Error =--\n')

    def setUp(self):
        self.quotes = [bot.Quote(s, Decimal('1'), Decimal(str(time.time())), 'https://public.example') for s in ('a', 'b')]
        self.passwords = {name: 'fixture-private-' + name for name, _ in bot.KEYS}
        self.plan = bot.posting_plan(bot.KEYS, 100000000, 1000, {})
        self.timeout = subprocess.CompletedProcess([], 1, self.TIMEOUT)
        self.good = subprocess.CompletedProcess([], 0, 'OK!\nTX HASH: fixture-hash')
        self.patches = [patch.object(bot.time, 'sleep'), patch('sys.stdout', new=io.StringIO())]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()

    def submit(self):
        bot.submit('gnokey', Path('/tmp/keys'), self.passwords, self.quotes, 100000000,
                   time.monotonic(), decisions=self.plan)

    def landed(self, name, price=100000000, height=1001):
        address = dict(bot.KEYS)[name]
        return (height, {address: Sample(price, height, 10000000)})

    def test_lost_reply_whose_attestation_landed_is_not_resent_and_later_keys_still_post(self):
        first = bot.KEYS[0][0]
        with patch.object(bot.subprocess, 'run', side_effect=[self.timeout, self.good, self.good]) as run, \
             patch.object(bot, 'read_posting_state', return_value=self.landed(first)):
            self.submit()
        self.assertEqual([c.args[0][-1] for c in run.call_args_list], [name for name, _ in bot.KEYS])

    def test_unknown_outcome_with_nothing_on_chain_is_sent_once_more(self):
        first = bot.KEYS[0][0]
        with patch.object(bot.subprocess, 'run', side_effect=[self.timeout, self.good, self.good, self.good]) as run, \
             patch.object(bot, 'read_posting_state', return_value=(1002, {})):
            self.submit()
        self.assertEqual([c.args[0][-1] for c in run.call_args_list], [first, first, bot.KEYS[1][0], bot.KEYS[2][0]])

    def test_two_unknown_outcomes_with_nothing_on_chain_stop_the_round(self):
        with patch.object(bot.subprocess, 'run', side_effect=[self.timeout, self.timeout]) as run, \
             patch.object(bot, 'read_posting_state', return_value=(1002, {})):
            with self.assertRaisesRegex(bot.Refused, 'outcome unknown twice'):
                self.submit()
        self.assertEqual(run.call_count, 2)

    def test_old_sample_or_other_price_does_not_count_as_landed(self):
        first = bot.KEYS[0][0]
        for state in (self.landed(first, height=1000), self.landed(first, price=99999999)):
            with patch.object(bot.subprocess, 'run', side_effect=[self.timeout, self.timeout]) as run, \
                 patch.object(bot, 'read_posting_state', return_value=state):
                with self.assertRaisesRegex(bot.Refused, 'outcome unknown twice'):
                    self.submit()
            self.assertEqual(run.call_count, 2)

    def test_unreadable_chain_during_reconcile_does_not_count_as_landed(self):
        with patch.object(bot.subprocess, 'run', side_effect=[self.timeout, self.timeout]), \
             patch.object(bot, 'read_posting_state', side_effect=bot.Refused('rpc down')) as reads:
            with self.assertRaisesRegex(bot.Refused, 'outcome unknown twice'):
                self.submit()
        self.assertEqual(reads.call_count, 2 * bot.RECONCILE_READS)

    def test_retry_rechecks_the_quote_batch_age_before_signing_again(self):
        with patch.object(bot.subprocess, 'run', side_effect=[self.timeout]) as run, \
             patch.object(bot, 'read_posting_state', return_value=(1002, {})), \
             patch.object(bot.time, 'monotonic', side_effect=[0, 1000]):
            with self.assertRaisesRegex(bot.Refused, 'expired'):
                bot.submit('gnokey', Path('/tmp/keys'), self.passwords, self.quotes, 100000000, 0, decisions=self.plan)
        self.assertEqual(run.call_count, 1)

    def test_definite_rejection_is_still_never_retried(self):
        rejected = subprocess.CompletedProcess([], 1, '--= Error =--\nData: unauthorized error\n')
        with patch.object(bot.subprocess, 'run', return_value=rejected) as run, \
             patch.object(bot, 'read_posting_state') as reads:
            with self.assertRaisesRegex(bot.Refused, 'no automatic retry'):
                self.submit()
        self.assertEqual(run.call_count, 1)
        reads.assert_not_called()


class GasLimitTests(unittest.TestCase):
    def test_gas_limit_covers_the_measured_20m_submit_with_room_and_fee_meets_min_price(self):
        self.assertGreaterEqual(bot.GAS_WANTED, 20_029_332 * 3 // 2)
        self.assertGreaterEqual(bot.SUBMISSION_FEE * 1000, bot.GAS_WANTED)  # 0.001 ugnot per gas

    def test_out_of_gas_is_a_definite_failure_and_is_not_resent(self):
        quotes = [bot.Quote(s, Decimal('1'), Decimal(str(time.time())), 'https://public.example') for s in ('a', 'b')]
        passwords = {name: 'fixture-private-' + name for name, _ in bot.KEYS}
        plan = bot.posting_plan(bot.KEYS, 100000000, 1000, {})
        out = subprocess.CompletedProcess([], 1, 'GAS USED: 40000001\nTX HASH: x\n--= Error =--\nData: out of gas error\n')
        with patch.object(bot.subprocess, 'run', return_value=out) as run, \
             patch.object(bot, 'read_posting_state') as reads, patch('sys.stdout', new=io.StringIO()):
            with self.assertRaisesRegex(bot.Refused, 'no automatic retry'):
                bot.submit('gnokey', Path('/tmp/keys'), passwords, quotes, 100000000, time.monotonic(), decisions=plan)
        self.assertEqual(run.call_count, 1)
        reads.assert_not_called()

class R0EmptyBalanceTests(unittest.TestCase):
    def test_R0_empty_bank_balance_is_zero_and_does_not_block_other_keys(self):
        with patch.object(bot, 'read_bank_balance', return_value=0), patch('sys.stdout', new=io.StringIO()):
            self.assertEqual(bot.check_runways('gnokey', Path('/tmp/keys'), allow_low=True), {name: 0 for name, _ in bot.KEYS})

if __name__ == '__main__':
    unittest.main()
