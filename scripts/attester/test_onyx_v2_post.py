import json
import shlex
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import mainnet_plan
import onyx_v2_plan
import onyx_v2_post
import schedule

INSIDE = datetime(2027, 1, 2, 12, 0, tzinfo=timezone.utc)
MNEMONICS = [' '.join(f'word{i}x{n}' for n in range(24)) for i in range(3)]
PRICE = 4281288
HEIGHT = 2_216_000

def node():
    return {'sync_info': {'latest_block_height': str(HEIGHT)}}

class FakeChain:
    """Answers the planner's reads the way Onyx does."""
    def __init__(self, live=True, posters=None, samples=None):
        self.live, self.samples = live, samples or {}
        self.posters = posters if posters is not None else [a for _, a in onyx_v2_plan.KEYS]
        self.paths = []

    def __call__(self, path, data, rpc):
        self.paths.append((path, data, rpc))
        assert rpc == onyx_v2_plan.RPC
        if path == 'vm/qpkgmeta_json':
            return json.dumps({'path': data, 'status': 'live' if self.live else 'inert'}), {}
        if data.endswith('.Posters()'):
            inner = ','.join(f'("{a}" .uverse.address)' for a in self.posters)
            return f'(slice[{inner}] []address)', {}
        address = data.split('"')[1]
        price, height = self.samples.get(address, (0, 0))
        return f'({price} int64)\n({height} int64)\n({"true" if height else "false"} bool)', {}

class PlanTests(unittest.TestCase):
    def prepare(self, chain):
        return onyx_v2_plan.prepare(fetch_query=chain, fetch_status=lambda rpc, c: node(),
                                    collect=lambda: (None, None, PRICE))

    def test_points_at_oracle_v2_on_onyx_not_mainnet(self):
        self.assertEqual(onyx_v2_plan.CHAIN, 'onyx-1')
        self.assertTrue(onyx_v2_plan.ORACLE.endswith('/imara/oracle/v2'))
        self.assertNotEqual(onyx_v2_plan.RPC, mainnet_plan.RPC)
        command = onyx_v2_plan.command('imara-mainnet-attester-1', PRICE)
        self.assertEqual(command[command.index('-chainid') + 1], 'onyx-1')
        self.assertEqual(command[command.index('-pkgpath') + 1], onyx_v2_plan.ORACLE)
        self.assertEqual(command[command.index('-func') + 1], 'Submit')
        self.assertNotIn('-send', command)

    def test_not_deployed_suggests_nothing(self):
        plan = self.prepare(FakeChain(live=False))
        self.assertEqual(plan['state'], 'not_deployed')
        self.assertEqual(plan['commands'], [])

    def test_every_key_posts_when_no_samples(self):
        plan = self.prepare(FakeChain())
        self.assertEqual(len(plan['commands']), 3)
        self.assertEqual(plan['price'], PRICE)

    def test_fresh_unchanged_sample_is_skipped(self):
        first = onyx_v2_plan.KEYS[0][1]
        plan = self.prepare(FakeChain(samples={first: (PRICE, HEIGHT - 10)}))
        self.assertEqual(len(plan['commands']), 2)
        skipped = [d for d in plan['decisions'] if d['decision'] == 'skip']
        self.assertEqual([d['address'] for d in skipped], [first])

    def test_poster_list_without_our_keys_refuses(self):
        with self.assertRaises(RuntimeError):
            self.prepare(FakeChain(posters=[onyx_v2_plan.KEYS[0][1]]))

    def test_malformed_sample_refuses(self):
        with self.assertRaises(RuntimeError):
            onyx_v2_plan.parse_attestation('(nope)')

class FakeGnokey:
    def __init__(self):
        self.calls = []

    def __call__(self, command, input, **kwargs):
        self.calls.append((command, input))
        if command[1] == 'add':
            name = command[-1]
            return SimpleNamespace(returncode=0,
                                   stdout=f'* {name} (local) - addr: {dict(onyx_v2_plan.KEYS)[name]} pub: x\n')
        return SimpleNamespace(returncode=0, stdout='OK!\nGAS USED:   3148550\nTX HASH:    abc=\n')

def plan(posting=('imara-mainnet-attester-2',), chain='onyx-1', oracle=None):
    decisions = [{'key': n, 'address': a, 'decision': 'post' if n in posting else 'skip',
                  'reason': 'heartbeat', 'age_blocks': 500, 'move_bps': '0'} for n, a in onyx_v2_plan.KEYS]
    return {'state': 'awaiting_exact_command_review_and_typed_yes', 'chain': chain,
            'oracle': oracle or onyx_v2_plan.ORACLE, 'price': PRICE, 'height': HEIGHT,
            'decisions': decisions, 'commands_sha256': 'x',
            'commands': [shlex.join(onyx_v2_plan.command(n, PRICE)) for n in posting]}

class PostTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.workdir = Path(self.tmp.name) / 'run'
        patcher = patch.object(schedule, 'utcnow', return_value=INSIDE)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_posts_only_due_key_to_onyx_oracle_v2(self):
        fake = FakeGnokey()
        with patch('builtins.print'):
            result = onyx_v2_post.execute('/bin/gnokey', self.workdir, MNEMONICS, run=fake,
                                          prepare=plan, balance=lambda _: 10**7)
        self.assertEqual(result, 0)
        posts = [c for c, _ in fake.calls if c[1] == 'maketx']
        self.assertEqual(len(posts), 1)
        self.assertEqual(posts[0][6:], onyx_v2_plan.command('imara-mainnet-attester-2', PRICE)[3:])
        self.assertFalse(self.workdir.exists())

    def test_uses_the_onyx_window_not_the_mainnet_one(self):
        # 10 January is after the mainnet window ends and inside the Onyx one.
        later = datetime(2027, 1, 10, tzinfo=timezone.utc)
        with patch.object(schedule, 'utcnow', return_value=later), patch('builtins.print'):
            result = onyx_v2_post.execute('/bin/gnokey', self.workdir, MNEMONICS, run=FakeGnokey(),
                                          prepare=plan, balance=lambda _: 10**7)
        self.assertEqual(result, 0)
        after = datetime(2027, 1, 31, tzinfo=timezone.utc)
        with patch.object(schedule, 'utcnow', return_value=after), self.assertRaises(schedule.Paused):
            onyx_v2_post.execute('/bin/gnokey', self.workdir, MNEMONICS, run=FakeGnokey(), prepare=plan)

    def test_mainnet_plan_is_refused(self):
        with patch('builtins.print'), self.assertRaises(onyx_v2_post.mainnet_post.Refused):
            onyx_v2_post.execute('/bin/gnokey', self.workdir, MNEMONICS, run=FakeGnokey(),
                                 prepare=lambda: plan(chain='gnoland-1', oracle=mainnet_plan.ORACLE),
                                 balance=lambda _: 10**7)

    def test_low_test_gnot_skips_without_restoring(self):
        fake = FakeGnokey()
        cost = onyx_v2_plan.GAS_FEE_UGNOT + onyx_v2_plan.MAX_DEPOSIT_UGNOT
        with patch('builtins.print'):
            result = onyx_v2_post.execute('/bin/gnokey', self.workdir, MNEMONICS, run=fake,
                                          prepare=plan, balance=lambda _: cost - 1)
        self.assertEqual(result, 1)
        self.assertEqual(fake.calls, [])

if __name__ == '__main__':
    unittest.main()
