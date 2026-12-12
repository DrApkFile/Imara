import unittest
from monitor_live import oracle_value

class OracleObserverTests(unittest.TestCase):
    def test_reads_actual_available_price_shape(self):
        self.assertEqual(oracle_value('(4358165 uint64)\n(true bool)\n("Clarion GNOT/USD; freshness enforced by Clarion (900 blocks)" string)'),
            {'price_8_decimals':4358165,'available':True,'source':'Clarion GNOT/USD; freshness enforced by Clarion (900 blocks)'})
    def test_unavailable_price_is_retained_as_unavailable(self):
        self.assertEqual(oracle_value('(0 uint64)\n(false bool)\n("Clarion unavailable" string)')['available'],False)
    def test_malformed_or_negative_prices_are_refused(self):
        for text in ['bad','(-1 uint64)\n(true bool)\n("Clarion" string)']:
            with self.assertRaises(ValueError):oracle_value(text)
