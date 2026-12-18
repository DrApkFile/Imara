from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import buffer_advice as advice
import bot
import demo_queue
import health
import schedule

def funding():
    rows=[]
    for n,((name,address),balance) in enumerate(zip(bot.KEYS,[130,105,115]),1):
        rows.append({'name':name,'address':address,'balance_ugnot':balance*1000000,
                     'target_with_20_percent_buffer_ugnot':100000000,'shortfall_ugnot':0,
                     'state':'FUNDED','would_run_out_before_cutoff':False,
                     'projected_exhaustion_at':'2026-12-23T00:00:00+00:00'})
    rows.append({'name':'imara-dev','address':advice.ADDRESS,'balance_ugnot':100000000,
                 'target_with_20_percent_buffer_ugnot':10000000,'shortfall_ugnot':0,'state':'FUNDED',
                 'projected_exhaustion_at':'2027-01-01T00:00:00+00:00'})
    return {'accounts':rows,'cost_data_stale':False}

class BufferAdviceTests(unittest.TestCase):
    def test_reports_current_dev_balance_protects_demo_and_names_the_least_headroom(self):
        with patch('subprocess.run') as signing:
            result=advice.advise(funding());signing.assert_not_called()
        self.assertEqual(result['balance_ugnot'],100000000)
        self.assertEqual(result['protected_ugnot'],30000000)
        self.assertEqual(result['available_ugnot'],70000000)
        self.assertEqual(result['watch_next']['name'],'imara-attester-2')
        self.assertEqual(result['recommendations'],[])
        self.assertFalse(result['automatic_transfers'])

    def test_recommends_the_actual_short_account_with_a_review_only_command(self):
        data=funding();data['accounts'][1].update(balance_ugnot=98000000,shortfall_ugnot=2000000,state='LOW_RESERVE')
        result=advice.advise(data);row=result['recommendations'][0]
        self.assertEqual(result['state'],'TOPUP_RECOMMENDED')
        self.assertEqual(row['address'],bot.KEYS[1][1])
        self.assertEqual((row['amount_ugnot'],row['fee_ugnot']),(2000000,25000))
        self.assertEqual(row['review_command'],'python3 scripts/attester/topup.py 2 --amount-ugnot 2000000')
        self.assertNotIn('--submit',row['review_command'])

    def test_projected_exhaustion_takes_priority_over_a_missing_reserve(self):
        data=funding()
        data['accounts'][1].update(balance_ugnot=99000000,shortfall_ugnot=1000000,state='LOW_RESERVE')
        data['accounts'][2].update(balance_ugnot=50000000,shortfall_ugnot=50000000,state='SHORTFALL',would_run_out_before_cutoff=True)
        rows=advice.advise(data)['recommendations']
        self.assertEqual([r['name'] for r in rows],['imara-attester-3','imara-attester-2'])

    def test_fee_is_reserved_and_announced_future_funding_is_not_spendable(self):
        data=funding();data['accounts'][-1]['balance_ugnot']=31000000
        data['accounts'][1].update(balance_ugnot=99000000,shortfall_ugnot=1000000,state='LOW_RESERVE')
        data['announced_credit_ugnot']=300000000
        result=advice.advise(data)
        self.assertEqual(result['state'],'BUFFER_SHORTFALL')
        self.assertEqual(result['additional_buffer_needed_ugnot'],25000)
        self.assertEqual(result['recommendations'][0]['buffer_coverage'],'MORE_BUFFER_NEEDED')
        self.assertFalse(result['announced_future_credits_counted'])

    def test_tiny_shortfall_is_rounded_up_for_a_reviewed_whole_gnot_topup(self):
        data=funding();data['accounts'][0].update(balance_ugnot=99999999,shortfall_ugnot=1,state='LOW_RESERVE')
        self.assertEqual(advice.advise(data)['recommendations'][0]['amount_ugnot'],1000000)

    def test_failed_balances_and_stale_costs_do_not_generate_a_transfer_plan(self):
        for modify in [lambda d:d['accounts'][-1].update(balance_ugnot=None),
                       lambda d:d['accounts'][1].update(balance_ugnot=None),
                       lambda d:d.update(cost_data_stale=True)]:
            data=funding();modify(data);result=advice.advise(data)
            self.assertEqual(result['state'],'UNVERIFIABLE')
            self.assertNotIn('recommendations',result)

    def test_cli_shows_dev_wallet_balance_and_watch_priority(self):
        data=funding();report={'at':'fixture','instances':[],'funding':data,'dev_buffer':advice.advise(data)}
        with patch.object(health,'probe',return_value=report),patch('sys.stdout',new=io.StringIO()) as text:
            self.assertEqual(health.main([]),0)
        self.assertIn(advice.ADDRESS,text.getvalue())
        self.assertIn('100.000000 GNOT',text.getvalue())
        self.assertIn('No Live top-up needed. Least reserve headroom: imara-attester-2',text.getvalue())

    def test_cli_cannot_report_success_when_buffer_advice_is_unverifiable(self):
        report={'at':'fixture','instances':[],'funding':funding(),
                'dev_buffer':{'address':advice.ADDRESS,'balance_ugnot':None,
                              'state':'UNVERIFIABLE','details':'balance read failed'}}
        with patch.object(health,'probe',return_value=report),patch('sys.stdout',new=io.StringIO()):
            self.assertEqual(health.main([]),2)

class HostedCapacityTests(unittest.TestCase):
    def test_hosted_calendar_counts_both_remote_layers_and_excludes_local_timers(self):
        start=datetime(2026,12,20,tzinfo=timezone.utc);end=start+timedelta(days=1)
        self.assertEqual(schedule.hosted_rounds(start,end),144)
        self.assertEqual(schedule.scheduled_rounds(start,end),216)

    def test_cutoff_timezone_and_subsecond_boundaries_are_exact(self):
        at=datetime(2026,12,25,23,47,tzinfo=timezone.utc)
        self.assertEqual(schedule.hosted_rounds(at),2)
        self.assertEqual(schedule.hosted_rounds(at+timedelta(microseconds=1)),1)
        self.assertEqual(schedule.hosted_rounds(schedule.PRIMARY_END),0)
        self.assertEqual(schedule.hosted_rounds(at,at+timedelta(microseconds=1)),1)
        with self.assertRaises(ValueError):schedule.hosted_rounds(datetime(2026,12,20))

    def test_queue_rotation_reads_unused_secret_slots_without_changing_old_slots(self):
        from test_demo_hosted import fixture
        manifest,env=fixture();value=env['IMARA_DEMO_QUEUE_1']
        manifest['chunk_start']=3;env.update(IMARA_DEMO_QUEUE_1='old batch remains intact',IMARA_DEMO_QUEUE_3=value)
        self.assertEqual(len(demo_queue.decode(manifest,env)),3)
        manifest.update(chunk_start=8,chunks=2)
        with self.assertRaisesRegex(demo_queue.demo.Refused,'manifest'):demo_queue.decode(manifest,env)

    def test_replenished_batch_can_cover_all_scheduled_slots_and_remains_bounded(self):
        from test_demo_hosted import fixture
        manifest,env=fixture(count=1536)
        self.assertEqual(len(demo_queue.decode(manifest,env)),1536)
        manifest['count']=2049
        with self.assertRaisesRegex(demo_queue.demo.Refused,'manifest'):demo_queue.decode(manifest,env)

    def test_signature_capacity_is_stricter_than_the_paid_post_forecast_and_has_no_timed_expiry(self):
        from test_demo_hosted import fixture
        manifest,_=fixture(count=3)
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'manifest.json';path.write_text(json.dumps(manifest))
            data={'accounts':[{'address':advice.ADDRESS,'remaining_posts':1}]}
            with patch.object(demo_queue,'MANIFEST',path),patch.object(demo_queue,'account',return_value=(6699,100)):
                result=health.queue_runway(data,now=demo_queue.schedule.PRIMARY_END-timedelta(hours=1))
        self.assertEqual(result['hosted_trigger_opportunities'],6)
        self.assertEqual(result['required_with_20_percent_reserve'],8)
        self.assertEqual(result['forecast_with_20_percent_reserve'],2)
        self.assertEqual(result['state'],'LOW_CAPACITY')
        self.assertIsNone(result['signature_expires_at'])
        self.assertFalse(result['incoming_gnot_consumes_sequence'])

if __name__=='__main__':unittest.main()
