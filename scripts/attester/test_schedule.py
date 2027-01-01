"""UTC cutoff, cadence and spending checks; never use a real key or RPC."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import io
from pathlib import Path
import re
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

import bot
import run_ci
import schedule

UTC = timezone.utc
ACTIVE = datetime(2026, 12, 12, tzinfo=UTC)


class WindowTests(unittest.TestCase):
    def test_workflow_requests_only_onyx_attesters_and_bounded_demo_signatures(self):
        workflow = Path(__file__).resolve().parents[2] / '.github/workflows/attester.yml'
        text = workflow.read_text()
        # The oracle-v2 job (the next version's feed) is the last job and the only
        # one that may read the team poster keys also used on mainnet.
        before, sep, v2_job = text.partition('\n  oracle-v2:\n')
        self.assertTrue(sep)
        self.assertNotRegex(v2_job, r'\n  [a-z][a-z0-9-]*:\n')
        names = set(re.findall(r'secrets\.([A-Z0-9_]+)', before))
        self.assertEqual(names, {f'IMARA_ATTESTER_{i}_MNEMONIC' for i in range(1, 4)} | {f'IMARA_DEMO_QUEUE_{i}' for i in range(1, 9)})
        self.assertEqual(set(re.findall(r'secrets\.([A-Z0-9_]+)', v2_job)),
                         {f'IMARA_MAINNET_ATTESTER_{i}_MNEMONIC' for i in range(1, 4)})

    def test_both_windows_include_start_and_exclude_stop(self):
        for start, stop in schedule.WINDOWS:
            with self.subTest(start=start):
                self.assertIsNone(schedule.active_window(start - timedelta(microseconds=1)))
                self.assertEqual(schedule.require_window(start), (start, stop))
                self.assertEqual(schedule.require_window(stop - timedelta(microseconds=1)), (start, stop))
                with self.assertRaises(schedule.Paused):
                    schedule.require_window(stop)

    def test_judging_has_no_former_gap_and_stops_at_january31(self):
        for now in (datetime(2026, 12, 16, 13, tzinfo=UTC),
                    datetime(2026, 12, 17, 11, 59, tzinfo=UTC),
                    datetime(2026, 12, 19, tzinfo=UTC),
                    datetime(2026, 12, 21, 23, 59, tzinfo=UTC),
                    datetime(2026, 12, 28, tzinfo=UTC),
                    datetime(2027, 1, 30, 23, 59, tzinfo=UTC)):
            self.assertIsNotNone(schedule.require_window(now))
        for now in (datetime(2027, 1, 31, tzinfo=UTC), datetime(2027, 2, 1, tzinfo=UTC)):
            with self.assertRaises(schedule.Paused): schedule.require_window(now)

    def test_mainnet_window_is_separate_and_stops_january_3(self):
        for now in (datetime(2026, 12, 27, 23, tzinfo=UTC), datetime(2027, 1, 2, 23, 59, tzinfo=UTC)):
            self.assertIsNotNone(schedule.require_mainnet_window(now))
        with self.assertRaises(schedule.Paused):
            schedule.require_mainnet_window(datetime(2027, 1, 3, tzinfo=UTC))
        self.assertIsNotNone(schedule.active_window(datetime(2027, 1, 3, tzinfo=UTC)))

    def test_checks_normalize_offsets_and_refuse_naive_timestamps(self):
        lagos = timezone(timedelta(hours=1))
        self.assertIsNone(schedule.active_window(datetime(2027, 1, 31, 1, tzinfo=lagos)))
        self.assertIsNotNone(schedule.active_window(datetime(2027, 1, 31, 0, tzinfo=lagos)))
        with self.assertRaises(ValueError):
            schedule.require_window(datetime(2026, 12, 12))

    def test_workflow_cron_has_exactly_72_offset_slots_20_minutes_apart(self):
        workflow = Path(__file__).resolve().parents[2] / '.github/workflows/attester.yml'
        expressions = re.findall(r"- cron: '([^']+)'", workflow.read_text())
        slots = []
        for expression in expressions:
            minute, hour, *date = expression.split()
            self.assertEqual(date, ['*', '*', '*'])
            self.assertEqual(hour, '*')
            first, last, step = 0, 23, 1
            slots.extend(60 * h + int(m) for h in range(first, last + 1, step) for m in minute.split(','))
        slots.sort()
        self.assertEqual(sorted(set(v % 60 for v in slots)), [17, 37, 57])
        self.assertEqual(len(set(slots)), 72)
        self.assertEqual(len(slots), 72)
        self.assertEqual([b - a for a, b in zip(slots, slots[1:] + [slots[0] + 1440])], [20] * 72)

    def test_counts_all_trigger_opportunities_and_conservative_spending_ceiling(self):
        start = datetime(2026, 12, 13, tzinfo=UTC)
        rounds = schedule.scheduled_rounds(start, schedule.PRIMARY_END)
        self.assertEqual((rounds, schedule.RUNS_PER_DAY), (10584, 216))
        cap = bot.SUBMISSION_FEE + bot.STORAGE_ALLOWANCE
        self.assertEqual(cap * schedule.RUNS_PER_DAY, 140_400_000)
        self.assertEqual(cap * rounds, 6_879_600_000)

    def test_manual_submit_after_cutoff_cannot_reach_preflight_or_sources(self):
        with patch.object(schedule, 'utcnow', return_value=schedule.PRIMARY_END), \
             patch.object(bot, 'preflight') as preflight, patch.object(bot, 'collect') as collect, \
             patch('sys.stdout', new=io.StringIO()):
            self.assertEqual(bot.main(['--submit']), 1)
            preflight.assert_not_called()
            collect.assert_not_called()

    def test_ci_after_cutoff_refuses_before_restoring_keys_or_creating_workdir(self):
        with tempfile.TemporaryDirectory() as parent:
            workdir = Path(parent) / 'ephemeral'
            with patch.object(schedule, 'utcnow', return_value=schedule.PRIMARY_END), \
                 patch.object(run_ci.subprocess, 'run') as run:
                with self.assertRaises(schedule.Paused):
                    run_ci.execute('gnokey', workdir, [])
                run.assert_not_called()
                self.assertFalse(workdir.exists())

    def test_dry_run_outside_window_still_allows_read_only_market_preview(self):
        with patch.object(schedule, 'utcnow', return_value=schedule.PRIMARY_END), \
             patch.object(bot, 'collect', return_value=([], None, None)) as collect, \
             patch.object(bot, 'submit') as submit, patch('sys.stdout', new=io.StringIO()):
            self.assertEqual(bot.main([]), 0)
            collect.assert_called_once()
            submit.assert_not_called()


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        self.quotes = [bot.Quote(source, Decimal('1'), Decimal(str(time.time())),
                                 'https://public.example') for source in ('a', 'b')]
        self.passwords = {name: 'invalid-private-fixture-' + name for name, _ in bot.KEYS}
        self.success = subprocess.CompletedProcess([], 0, 'OK!\nTX HASH: fixture-hash')

    def submit(self, **kwargs):
        bot.submit('gnokey', Path('/tmp/invalid-fixture'), self.passwords,
                   self.quotes, 100_000_000, time.monotonic(), **kwargs)

    def test_high_balance_still_enforces_600000ugnot_storage_ceiling(self):
        balances = {name: 143_125_000 for name, _ in bot.KEYS}
        with patch.object(schedule, 'utcnow', return_value=ACTIVE), \
             patch.object(bot.subprocess, 'run', return_value=self.success) as run, \
             patch('sys.stdout', new=io.StringIO()):
            self.submit(balances=balances)
            self.assertEqual(run.call_count, 3)
            for call in run.call_args_list:
                command = call.args[0]
                self.assertEqual(command[command.index('-simulate') + 1], 'skip')
                self.assertEqual(command[command.index('-gas-wanted') + 1], '40000000')
                self.assertEqual(command[command.index('-max-deposit') + 1], '600000ugnot')
                self.assertEqual(command[command.index('-gas-fee') + 1], '50000ugnot')
                self.assertEqual(command[command.index('-chainid') + 1], 'onyx-1')

    def test_cutoff_between_keys_prevents_next_broadcast_without_retry(self):
        with patch.object(schedule, 'utcnow', side_effect=[schedule.PRIMARY_END - timedelta(seconds=1),
                                                          schedule.PRIMARY_END]), \
             patch.object(bot.subprocess, 'run', return_value=self.success) as run, \
             patch('sys.stdout', new=io.StringIO()):
            with self.assertRaisesRegex(bot.Refused, 'paused'):
                self.submit()
            self.assertEqual(run.call_count, 1)
            self.assertEqual(run.call_args.args[0][-1], bot.KEYS[0][0])

    def test_direct_submit_outside_window_never_broadcasts(self):
        with patch.object(schedule, 'utcnow', return_value=schedule.PRIMARY_END), \
             patch.object(bot.subprocess, 'run') as run:
            with self.assertRaisesRegex(bot.Refused, 'paused'):
                self.submit()
            run.assert_not_called()
