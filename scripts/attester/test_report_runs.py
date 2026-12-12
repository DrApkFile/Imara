import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import report_runs

class RunReportTests(unittest.TestCase):
    def collect(self, events, conclusion='success'):
        metadata={'databaseId':1,'status':'completed','conclusion':conclusion}
        log='\n'.join('fixture\tstep\tat\t'+json.dumps(event) for event in events)
        with tempfile.TemporaryDirectory() as temporary, patch.object(report_runs.subprocess,'check_output',side_effect=[json.dumps(metadata),log]):
            return report_runs.collect(1,Path(temporary))

    def test_confirmed_post_reports_measured_fee_and_storage_total(self):
        record=self.collect([{'event':'submission_intent'}, {'event':'submit','key':'fixture',
            'price_8_decimals':100000000,'tx_hash':'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=',
            'exit_code':0,'output':'HEIGHT: 123\nGAS USED: 456\nSTORAGE FEE: 17ugnot\nTOTAL TX COST: 42ugnot'}])
        self.assertEqual(record['total_measured_ugnot'],42)
        self.assertEqual(record['confirmed_posts'],1)
        self.assertEqual(record['submissions'][0]['storage_fee_ugnot'],17)

    def test_unknown_broadcast_never_becomes_a_zero_cost_claim(self):
        record=self.collect([{'event':'submission_intent'},{'event':'refused','reason':'unknown broadcast outcome'}],'failure')
        self.assertIsNone(record['total_measured_ugnot'])
        self.assertFalse(record['no_submission_intent'])

    def test_failed_read_before_any_submission_has_zero_transaction_cost(self):
        record=self.collect([{'event':'refused','reason':'RPC read timed out'}],'failure')
        self.assertEqual(record['total_measured_ugnot'],0)
        self.assertTrue(record['no_submission_intent'])

if __name__=='__main__':unittest.main()
