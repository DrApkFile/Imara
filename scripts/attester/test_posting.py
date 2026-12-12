from decimal import Decimal
import io
import json
from pathlib import Path
import subprocess
import time
import unittest
from unittest.mock import patch

import bot
from posting import Sample, parse_submissions, posting_plan
import schedule
from datetime import datetime, timezone

ACTIVE = datetime(2026, 12, 12, tzinfo=timezone.utc)

class PostingTests(unittest.TestCase):
    def samples(self, price=100000000, at=100):
        return {address: Sample(price, at, 10000000) for _, address in bot.KEYS}

    def test_recent_unchanged_and_sub_half_percent_samples_skip(self):
        for price in (100000000, 100499999, 99500001):
            plan = posting_plan(bot.KEYS, price, 549, self.samples())
            self.assertTrue(all(d['decision'] == 'skip' for d in plan.values()))

    def test_exact_450_block_heartbeat_posts_even_without_market_move(self):
        plan = posting_plan(bot.KEYS, 100000000, 550, self.samples())
        self.assertTrue(all(d['reason'] == 'heartbeat' and d['decision'] == 'post' for d in plan.values()))

    def test_exact_half_percent_in_either_direction_posts(self):
        for price in (100500000, 99500000):
            plan = posting_plan(bot.KEYS, price, 101, self.samples())
            self.assertTrue(all(d['reason'] == 'market_move' and d['decision'] == 'post' for d in plan.values()))

    def test_decisions_use_each_signers_own_price_and_height(self):
        samples = self.samples()
        samples[bot.KEYS[1][1]] = Sample(99000000, 120, 10000000)
        del samples[bot.KEYS[2][1]]
        plan = posting_plan(bot.KEYS, 100000000, 130, samples)
        self.assertEqual([plan[name]['reason'] for name, _ in bot.KEYS], ['fresh_unchanged', 'market_move', 'no_sample'])

    def test_future_height_and_invalid_chain_or_market_values_refuse(self):
        with self.assertRaisesRegex(ValueError, 'ahead'):
            posting_plan(bot.KEYS, 100000000, 99, self.samples())
        for height in (0, -1, True, '100'):
            with self.assertRaises(ValueError):posting_plan(bot.KEYS, 100000000, height, {})
        for price in (0, -1, True, '100'):
            with self.assertRaises(ValueError):posting_plan(bot.KEYS, price, 100, {})

    def test_parses_actual_chain_shape_and_refuses_malformed_or_duplicate_samples(self):
        address = bot.KEYS[0][1]
        raw = f'("{address}=100000000@100#10000000" string)\n(true bool)'
        self.assertEqual(parse_submissions(raw), {address: Sample(100000000, 100, 10000000)})
        self.assertEqual(parse_submissions('("" string)\n(false bool)'), {})
        for text in ('bad', raw.replace('true', 'false'), raw.replace('@100', '@0'),
                     f'("{address}=1@1#1,{address}=2@2#2" string)\n(true bool)'):
            with self.assertRaises(ValueError):parse_submissions(text)

    def test_gno_zero_value_string_is_a_normal_empty_feed(self):
        self.assertEqual(parse_submissions('( string)\n(true bool)'), {})
        self.assertEqual(parse_submissions('( string)\n(false bool)'), {})

    def test_mixed_round_only_signs_keys_that_need_posting(self):
        samples = self.samples()
        samples[bot.KEYS[1][1]] = Sample(98000000, 100, 10000000)
        plan = posting_plan(bot.KEYS, 100000000, 110, samples)
        quotes = [bot.Quote(source, Decimal('1'), Decimal(str(time.time())), 'https://public.example') for source in ('a', 'b')]
        result = subprocess.CompletedProcess([], 0, 'OK!\nTX HASH: fixture')
        with patch.object(schedule, 'utcnow', return_value=ACTIVE), patch.object(bot.subprocess, 'run', return_value=result) as run, patch('sys.stdout', new=io.StringIO()):
            bot.submit('gnokey', Path('/tmp/fixture'), {bot.KEYS[1][0]: 'invalid-fixture'}, quotes,
                       100000000, time.monotonic(), decisions=plan)
        self.assertEqual(run.call_count, 1)
        self.assertEqual(run.call_args.args[0][-1], bot.KEYS[1][0])

    def test_all_skip_spends_zero_and_never_loads_passwords_or_signs(self):
        plan = posting_plan(bot.KEYS, 100000001, 110, self.samples())
        out = io.StringIO()
        with patch.object(schedule, 'utcnow', return_value=ACTIVE), \
             patch.object(bot, 'preflight', return_value={}), \
             patch.object(bot, 'collect', return_value=([], None, 100000001)), \
             patch.object(bot, 'read_posting_state', return_value=(110, self.samples())), \
             patch.object(bot, 'verify') as verify, patch.object(bot, 'load_passwords') as passwords, \
             patch.object(bot.subprocess, 'run') as sign, patch('sys.stdout', out):
            self.assertEqual(bot.main(['--submit']), 0)
            passwords.assert_not_called();sign.assert_not_called()
            verify.assert_called_once_with(100000001, decisions=plan)
        summary = [json.loads(line) for line in out.getvalue().splitlines() if 'round_decision' in line][0]
        self.assertEqual((summary['posts'], summary['skips'], summary['all_skip_cost_ugnot']), (0, 3, 0))

    def test_skipped_prices_need_not_equal_the_new_market_rounding_during_verification(self):
        plan = posting_plan(bot.KEYS, 100000001, 110, self.samples())
        with patch.object(bot, 'rpc_query', return_value='(100000000 int64)\n(3 int)\n(true bool)'), \
             patch.object(bot, 'read_posting_state', return_value=(110, self.samples())), patch('sys.stdout', new=io.StringIO()):
            bot.verify(100000001, decisions=plan)

    def test_verification_refuses_missing_or_stale_own_sample_despite_another_quorum(self):
        for samples in ({}, self.samples(at=1)):
            with patch.object(bot, 'rpc_query', return_value='(100000000 int64)\n(3 int)\n(true bool)'), \
                 patch.object(bot, 'read_posting_state', return_value=(1000, samples)), patch.object(bot.time, 'sleep'), patch('sys.stdout', new=io.StringIO()):
                with self.assertRaises(bot.Refused):bot.verify(100000000)

    def test_confirmed_last_post_can_appear_on_a_later_read_without_resigning(self):
        partial = self.samples()
        del partial[bot.KEYS[2][1]]
        with patch.object(bot, 'rpc_query', return_value='(100000000 int64)\n(3 int)\n(true bool)'), \
             patch.object(bot, 'read_posting_state', side_effect=[(110, partial), (111, self.samples())]), \
             patch.object(bot.time, 'sleep') as delay, patch.object(bot.subprocess, 'run') as sign, \
             patch('sys.stdout', new=io.StringIO()):
            bot.verify(100000000)
            delay.assert_called_once_with(2)
            sign.assert_not_called()

    def test_failed_post_stops_without_retrying_after_skipped_keys(self):
        samples = self.samples();del samples[bot.KEYS[1][1]]
        plan = posting_plan(bot.KEYS, 100000000, 110, samples)
        quotes = [bot.Quote(source, Decimal('1'), Decimal(str(time.time())), 'https://public.example') for source in ('a', 'b')]
        with patch.object(schedule, 'utcnow', return_value=ACTIVE), \
             patch.object(bot.subprocess, 'run', side_effect=subprocess.TimeoutExpired('fixture', 90)) as sign, patch('sys.stdout', new=io.StringIO()):
            with self.assertRaisesRegex(bot.Refused, 'reconcile'):
                bot.submit('gnokey', Path('/tmp/fixture'), {bot.KEYS[1][0]: 'invalid-fixture'}, quotes,
                           100000000, time.monotonic(), decisions=plan)
        self.assertEqual(sign.call_count, 1)
