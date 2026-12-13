from datetime import datetime, timezone
import io
import json
import unittest
from unittest.mock import patch

import health

ADDRESS = 'g1ad2t233d3gqs063zq0l8ktuvz5yu3ccuz7kjdk'

def values(at=100, available=True):
    oracle = f'(100000000 uint64)\n({str(available).lower()} bool)\n("fixture" string)'
    return {'live_price': oracle, 'live_params': '(900 int64)\n(3 int)\n(true bool)',
            'live_samples': '(' + json.dumps(','.join(
                address + f'=100000000@{at}#10000000' for address in
                [ADDRESS, 'g10z3eszwh5f6plc36fs4qqadv9e98vxlyx7zgun', 'g1ykut7qhdk6v5jf8ze9rn6hp3v8qmdpll8xfz2p'])) + ' string)\n(true bool)',
            'demo_price': oracle, 'demo_height': f'({at} int64)', 'demo_window': '(900 int64)'}

class HealthTests(unittest.TestCase):
    def test_reports_both_real_age_and_separate_attester_requirements(self):
        for name, required in [('Live', 3), ('Demo', 1)]:
            row = health.summarize(name, values(), 200)
            self.assertEqual(row['state'], 'AVAILABLE')
            self.assertEqual(row['youngest_age_blocks'], 100)
            self.assertEqual(row['fresh'], required)
            self.assertEqual(row['required'], required)

    def test_exact_900_block_boundary_is_fresh_and_901_is_frozen(self):
        for name in ['Live', 'Demo']:
            self.assertEqual(health.summarize(name, values(), 1000)['state'], 'AVAILABLE')
            row = health.summarize(name, values(available=False), 1001)
            self.assertEqual(row['state'], 'FROZEN')
            self.assertEqual(row['oldest_age_blocks'], 901)
            self.assertEqual(row['fresh'], 0)

    def test_empty_feed_and_unset_demo_are_normal_frozen_states(self):
        data = values(available=False)
        data.update(live_samples='( string)\n(false bool)', demo_height='(0 int64)')
        for name in ['Live', 'Demo']:
            row = health.summarize(name, data, 100)
            self.assertEqual(row['state'], 'FROZEN')
            self.assertIsNone(row['youngest_age_blocks'])

    def test_two_attesters_do_not_satisfy_the_current_onyx_live_quorum(self):
        data = values();samples = data['live_samples']
        encoded = samples[:samples.index(' string)')][1:]
        data['live_samples'] = '(' + json.dumps(','.join(json.loads(encoded).split(',')[:2])) + ' string)\n(true bool)'
        row = health.summarize('Live', data, 200)
        self.assertEqual(row['fresh'], 2)
        self.assertEqual(row['state'], 'FROZEN')
        self.assertFalse(row['available'])

    def test_future_samples_and_malformed_parameters_are_unverifiable(self):
        with self.assertRaisesRegex(ValueError, 'ahead'):
            health.summarize('Live', values(201), 200)
        data = values();data['live_params'] = '(0 int64)\n(0 int)'
        with self.assertRaisesRegex(ValueError, 'parameters'):
            health.summarize('Live', data, 200)

    def probe(self, failed=None, wrong_chain=False, failed_status=False):
        data = values()
        def read(path, expression):
            key = next(key for key, target in health.READS.items() if target == expression)
            if key == failed:
                raise OSError('fixture timeout reading ' + key)
            return data[key]
        status = {'result': {'node_info': {'network': 'gnoland-1' if wrong_chain else 'onyx-1'},
                  'sync_info': {'catching_up': False, 'latest_block_height': '200',
                                'latest_block_time': datetime.now(timezone.utc).isoformat()}}}
        with patch.object(health, 'query', side_effect=read), \
             patch.object(health, 'rpc_read', side_effect=OSError('status timeout') if failed_status else None,
                          return_value=status), patch('demo_local.subprocess.run') as signing, patch.object(health, 'funding_probe', return_value={'accounts': []}):
            result = health.probe()
            signing.assert_not_called()
            return result

    def test_failed_live_read_does_not_hide_healthy_demo(self):
        rows = self.probe(failed='live_samples')['instances']
        self.assertEqual([row['state'] for row in rows], ['UNREACHABLE', 'AVAILABLE'])
        self.assertIn('live_samples', rows[0]['details'])

    def test_failed_demo_read_does_not_hide_healthy_live(self):
        rows = self.probe(failed='demo_height')['instances']
        self.assertEqual([row['state'] for row in rows], ['AVAILABLE', 'UNREACHABLE'])

    def test_rpc_timeout_or_wrong_network_is_never_called_frozen(self):
        for options in [{'failed_status': True}, {'wrong_chain': True}]:
            rows = self.probe(**options)['instances']
            self.assertEqual([row['state'] for row in rows], ['UNREACHABLE', 'UNREACHABLE'])

    def test_cli_prints_counts_and_returns_distinct_unavailable_exit_codes(self):
        for state, code in [('AVAILABLE', 0), ('FROZEN', 1), ('UNREACHABLE', 2)]:
            row = health.summarize('Demo', values(), 200)
            row.update(state=state, details='fixture RPC failure')
            with patch.object(health, 'probe', return_value={'at': 'fixture', 'instances': [row]}), \
                 patch('sys.stdout', new=io.StringIO()) as output:
                self.assertEqual(health.main([]), code)
                self.assertIn(state, output.getvalue())
                if state != 'UNREACHABLE':
                    self.assertIn('1/1', output.getvalue())
                    self.assertIn('age 100 blocks', output.getvalue())

if __name__ == '__main__':
    unittest.main()
