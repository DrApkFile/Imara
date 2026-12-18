import shlex
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import mainnet_plan
import mainnet_post
import schedule

INSIDE = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)
MNEMONICS = [' '.join(f'word{i}x{n}' for n in range(24)) for i in range(3)]
PRICE = 4281288

def plan(posting=('imara-mainnet-attester-1', 'imara-mainnet-attester-3'), price=PRICE):
    decisions = [{'key': name, 'address': address, 'decision': 'post' if name in posting else 'skip',
                  'reason': 'no_sample' if name in posting else 'fresh_unchanged',
                  'age_blocks': None, 'move_bps': None} for name, address in mainnet_plan.KEYS]
    commands = [shlex.join(mainnet_plan.command(name, price)) for name in posting]
    return {'state': mainnet_post.READY, 'chain': 'gnoland-1', 'oracle': mainnet_plan.ORACLE,
            'price': price, 'height': 1000, 'decisions': decisions, 'commands': commands,
            'commands_sha256': 'x'}

class FakeGnokey:
    def __init__(self, post_output='OK!\nGAS USED:   2148550\nTX HASH:    abc=\n', wrong_address=False):
        self.calls, self.post_output, self.wrong_address = [], post_output, wrong_address

    def __call__(self, command, input, **kwargs):
        self.calls.append((command, input))
        self.workdir_mode = Path(command[command.index('-home') + 1]).parent.stat().st_mode & 0o777
        if command[1] == 'add':
            name = command[-1]
            address = dict(mainnet_plan.KEYS)[name]
            if self.wrong_address:
                address = 'g1' + 'q' * 38
            return SimpleNamespace(returncode=0, stdout=f'* {name} (local) - addr: {address} pub: x\n')
        return SimpleNamespace(returncode=0, stdout=self.post_output + input)

class MainnetPostTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.workdir = Path(self.tmp.name) / 'run'
        patcher = patch.object(schedule, 'utcnow', return_value=INSIDE)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.tmp.cleanup)

    def run_post(self, fake, prepared=None, balance=10**6):
        return mainnet_post.execute('/bin/gnokey', self.workdir, MNEMONICS, run=fake,
                                    prepare=lambda: prepared or plan(), balance=lambda _: balance)

    def test_nothing_deployed_means_no_keys_and_no_calls(self):
        fake = FakeGnokey()
        result = self.run_post(fake, prepared={'state': 'not_deployed', 'chain': 'gnoland-1'})
        self.assertEqual(result, 0)
        self.assertEqual(fake.calls, [])
        self.assertFalse(self.workdir.exists())

    def test_only_due_signers_post_with_simulation_and_planner_caps(self):
        fake = FakeGnokey()
        with patch('builtins.print') as printed:
            self.assertEqual(self.run_post(fake), 0)
        adds = [c for c, _ in fake.calls if c[1] == 'add']
        posts = [c for c, _ in fake.calls if c[1] == 'maketx']
        self.assertEqual([c[-1] for c in adds], ['imara-mainnet-attester-1', 'imara-mainnet-attester-3'])
        self.assertEqual(len(posts), 2)
        for command in posts:
            self.assertNotIn('-simulate', command)
            self.assertEqual(command[3:6][0], '-home')
            self.assertIn('-insecure-password-stdin', command)
            self.assertEqual(command[6:], mainnet_plan.command(command[-1], PRICE)[3:])
        self.assertEqual(fake.workdir_mode, 0o700)
        self.assertFalse(self.workdir.exists())
        text = ' '.join(str(c) for c in printed.call_args_list)
        for secret in MNEMONICS:
            self.assertNotIn(secret, text)
        for _, password in fake.calls:
            self.assertNotIn(password.strip().split('\n')[-1], text)

    def test_low_balance_skips_without_restoring_and_fails_the_run(self):
        fake = FakeGnokey()
        with patch('builtins.print'):
            self.assertEqual(self.run_post(fake, balance=mainnet_post.COST_UGNOT - 1), 1)
        self.assertEqual(fake.calls, [])

    def test_refused_post_is_not_retried(self):
        fake = FakeGnokey(post_output='--= Error =--\nsimulation failed\n')
        with patch('builtins.print'):
            self.assertEqual(self.run_post(fake), 1)
        self.assertEqual(sum(c[1] == 'maketx' for c, _ in fake.calls), 2)

    def test_timeout_is_reported_not_retried(self):
        fake = FakeGnokey()
        def run(command, input, **kwargs):
            if command[1] == 'maketx':
                fake.calls.append((command, input))
                raise subprocess.TimeoutExpired(command, 90)
            return fake(command, input, **kwargs)
        with patch('builtins.print'):
            result = mainnet_post.execute('/bin/gnokey', self.workdir, MNEMONICS, run=run,
                                          prepare=plan, balance=lambda _: 10**6)
        self.assertEqual(result, 1)
        self.assertEqual(sum(c[1] == 'maketx' for c, _ in fake.calls), 2)

    def test_wrong_mnemonic_address_stops_before_any_post(self):
        fake = FakeGnokey(wrong_address=True)
        with patch('builtins.print'), self.assertRaises(mainnet_post.Refused):
            self.run_post(fake)
        self.assertFalse(any(c[1] == 'maketx' for c, _ in fake.calls))
        self.assertFalse(self.workdir.exists())

    def test_post_that_differs_from_printed_plan_is_refused(self):
        prepared = plan()
        prepared['commands'] = [shlex.join(mainnet_plan.command(n, PRICE + 1))
                                for n in ('imara-mainnet-attester-1', 'imara-mainnet-attester-3')]
        fake = FakeGnokey()
        with patch('builtins.print'), self.assertRaises(mainnet_post.Refused):
            self.run_post(fake, prepared=prepared)
        self.assertEqual(fake.calls, [])

    def test_missing_secret_or_closed_window_refuses_before_reading_chain(self):
        called = []
        with self.assertRaises(ValueError):
            mainnet_post.execute('/bin/gnokey', self.workdir, MNEMONICS[:2], run=FakeGnokey(),
                                 prepare=lambda: called.append(1))
        with patch.object(schedule, 'utcnow', return_value=datetime(2026, 12, 26, tzinfo=timezone.utc)), \
             self.assertRaises(schedule.Paused):
            mainnet_post.execute('/bin/gnokey', self.workdir, MNEMONICS, run=FakeGnokey(),
                                 prepare=lambda: called.append(1))
        self.assertEqual(called, [])

    def test_child_environment_drops_every_attester_secret(self):
        with patch.dict('os.environ', {'IMARA_MAINNET_ATTESTER_1_MNEMONIC': 'x', 'IMARA_ATTESTER_1_MNEMONIC': 'y',
                                       'PATH': '/bin'}):
            env = mainnet_post.clean_environment()
        self.assertEqual(env.get('PATH'), '/bin')
        self.assertFalse(any(k.startswith('IMARA_') for k in env))

if __name__ == '__main__':
    unittest.main()
