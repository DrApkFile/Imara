import base64
from datetime import timedelta
from argparse import Namespace
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import zlib

import demo_hosted as hosted
import demo_queue as queue
import demo_schedule as schedule
import health

def document():
    return {'msg':[dict(queue.EXPECTED)], 'fee':dict(queue.FEE),
            'signatures':[{'fixture':'public signature'}], 'memo':''}

def fixture(count=3):
    blob=base64.b64encode(zlib.compress(json.dumps([document() for _ in range(count)]).encode())).decode()
    manifest={'version':1,'chain':'onyx-1','address':queue.demo.ADDRESS,'account_number':6699,
              'start_sequence':100,'count':count,'chunks':1,'sha256':hashlib.sha256(blob.encode()).hexdigest(),
              'cutoff':schedule.PRIMARY_END.isoformat()}
    return manifest,{'IMARA_DEMO_QUEUE_1':blob}

class QueueTests(unittest.TestCase):
    def test_queue_contains_only_exact_demo_calls_and_cannot_be_repurposed(self):
        manifest,environment=fixture()
        self.assertEqual(len(queue.decode(manifest,environment)),3)
        for mutate in [lambda d:d['msg'][0].update(send='1ugnot'),
                       lambda d:d['msg'][0].update(func='WithdrawColl'),
                       lambda d:d['msg'][0].update(pkg_path='gno.land/r/other/realm'),
                       lambda d:d['fee'].update(gas_fee='9999999ugnot'),
                       lambda d:d.update(memo='unreviewed')]:
            changed=document();mutate(changed)
            with self.assertRaisesRegex(queue.demo.Refused,'differs'):
                queue.validate_document(changed)

    def test_missing_or_mixed_secret_batches_refuse_before_use(self):
        manifest,environment=fixture()
        for data in [{},{'IMARA_DEMO_QUEUE_1':environment['IMARA_DEMO_QUEUE_1']+'x'}]:
            with self.assertRaisesRegex(queue.demo.Refused,'incomplete'):
                queue.decode(manifest,data)

    def test_mainnet_wrong_cutoff_or_unbounded_manifest_is_refused(self):
        manifest,environment=fixture()
        for changed in [dict(chain='gnoland-1'),dict(count=2049),dict(cutoff='2027-01-01'),dict(start_sequence=-1)]:
            with self.assertRaisesRegex(queue.demo.Refused,'manifest'):
                queue.decode({**manifest,**changed},environment)

    def test_ci_cannot_build_a_queue_or_access_the_local_signing_key(self):
        with patch.dict('os.environ',{'GITHUB_ACTIONS':'true'}), patch.object(queue,'account') as account:
            with self.assertRaisesRegex(queue.demo.Refused,'local only'): queue.build(Namespace())
            account.assert_not_called()

    def test_health_reports_the_signed_call_reserve_and_alerts_before_exhaustion(self):
        manifest,_=fixture(count=3)
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'manifest.json';path.write_text(json.dumps(manifest))
            funding={'accounts':[{'address':queue.demo.ADDRESS,'remaining_posts':2}]}
            with patch.object(queue,'MANIFEST',path),patch.object(queue,'account',return_value=(6699,100)):
                result=health.queue_runway(funding,now=schedule.PRIMARY_END-timedelta(minutes=20))
                self.assertEqual(result['state'],'AVAILABLE')
                self.assertEqual(result['required_with_20_percent_reserve'],3)
            with patch.object(queue,'MANIFEST',path),patch.object(queue,'account',return_value=(6699,101)):
                self.assertEqual(health.queue_runway(funding,now=schedule.PRIMARY_END-timedelta(minutes=20))['state'],'LOW_CAPACITY')

    def test_failed_queue_capacity_read_is_unverifiable_and_does_not_sign(self):
        manifest,_=fixture()
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'manifest.json';path.write_text(json.dumps(manifest))
            with patch.object(queue,'MANIFEST',path),patch.object(queue,'account',side_effect=OSError('RPC timeout')),patch('subprocess.run') as sign:
                result=health.queue_runway({'accounts':[{'address':queue.demo.ADDRESS,'remaining_posts':2}]})
                self.assertEqual(result['state'],'UNVERIFIABLE');sign.assert_not_called()

    def test_local_backups_inside_the_repository_are_refused_before_key_access(self):
        args=Namespace(count=1,workdir=Path(queue.__file__).parent/'private-fixture')
        with patch.dict('os.environ',{'GITHUB_ACTIONS':'false'}), patch.object(schedule,'require_window'),patch.object(queue,'account') as account:
            with self.assertRaisesRegex(queue.demo.Refused,'outside the repository'):queue.build(args)
            account.assert_not_called()

class HostedTests(unittest.TestCase):
    def setUp(self):
        self.root=tempfile.TemporaryDirectory();self.addCleanup(self.root.cleanup)
        self.args=Namespace(workdir=Path(self.root.name)/'call',verifier=Path('/tmp/public-verifier'),gnokey='gnokey')
        active=patch.object(schedule,'require_window');active.start();self.addCleanup(active.stop)

    def test_fresh_demo_skips_without_restoring_a_wallet_or_reading_queue_secrets(self):
        with patch.object(hosted.demo,'chain_status',return_value={'sync_info':{'latest_block_height':'500'}}),patch.object(hosted.demo,'price',return_value={'height':300,'available':True,'dollar':True}),patch.object(queue,'decode') as decode,patch.object(hosted,'latest_intent') as history:
            self.assertFalse(hosted.prepare(self.args));decode.assert_not_called();history.assert_not_called()
            self.assertEqual(json.loads((self.args.workdir/'result.json').read_text())['cost_ugnot'],0)

    def test_pending_current_nonce_blocks_all_further_broadcasts(self):
        intent={'chain':'onyx-1','address':queue.demo.ADDRESS,'account_number':6699,'sequence':100,'hash':'fixture'}
        for nonce in [99,100]:
            with self.assertRaisesRegex(queue.demo.Refused,'never automatically retry'):
                hosted.guard_previous(intent,6699,nonce)
        with patch('sys.stdout',new=io.StringIO()):hosted.guard_previous(intent,6699,101)

    def test_other_mainnet_or_account_artifact_cannot_clear_the_guard(self):
        with self.assertRaisesRegex(queue.demo.Refused,'identity'):
            hosted.guard_previous({'chain':'gnoland-1'},6699,101)

    def test_selects_current_nonce_even_when_other_local_transactions_consumed_earlier_slots(self):
        manifest,environment=fixture();manifest_path=Path(self.root.name)/'manifest.json';manifest_path.write_text(json.dumps(manifest))
        with patch.object(hosted.demo,'chain_status',return_value={'sync_info':{'latest_block_height':'1000'}}),patch.object(hosted.demo,'price',return_value={'height':100,'available':False,'dollar':True}),patch.object(queue,'account',return_value=(6699,102)),patch.object(hosted,'latest_intent',return_value=None),patch.object(queue,'MANIFEST',manifest_path),patch.dict('os.environ',environment),patch.object(queue,'verify_document',return_value={'hash_base64':'A'*43+'='}) as verify:
            self.assertTrue(hosted.prepare(self.args));self.assertEqual(verify.call_args.args[2],102)
            intent=json.loads((self.args.workdir/'intent.json').read_text())
            self.assertEqual(intent['remaining_signed_calls'],1)

    def test_demo_posts_at_300_blocks_to_keep_margin_for_a_late_twenty_minute_trigger(self):
        manifest,environment=fixture();manifest_path=Path(self.root.name)/'manifest.json';manifest_path.write_text(json.dumps(manifest))
        for age,expected in [(299,False),(300,True)]:
            args=Namespace(**{**vars(self.args),'workdir':Path(self.root.name)/str(age)})
            with patch.object(hosted.demo,'chain_status',return_value={'sync_info':{'latest_block_height':'1000'}}),patch.object(hosted.demo,'price',return_value={'height':1000-age,'available':True,'dollar':True}),patch.object(queue,'account',return_value=(6699,100)),patch.object(hosted,'latest_intent',return_value=None),patch.object(queue,'MANIFEST',manifest_path),patch.dict('os.environ',environment),patch.object(queue,'verify_document',return_value={'hash_base64':'A'*43+'='}):
                self.assertEqual(hosted.prepare(args),expected)

    def test_expired_window_fails_before_any_rpc_secret_or_broadcast(self):
        with patch.object(schedule,'require_window',side_effect=schedule.Paused('cutoff')),patch.object(hosted.demo,'chain_status') as read,patch('subprocess.run') as broadcast:
            with self.assertRaises(schedule.Paused):hosted.prepare(self.args)
            read.assert_not_called();broadcast.assert_not_called()

    def test_broadcast_transport_timeout_is_attempted_once_and_preserves_the_known_hash(self):
        self.args.workdir.mkdir()
        intent={'account_number':6699,'sequence':100,'hash':'A'*43+'='}
        (self.args.workdir/'intent.json').write_text(json.dumps(intent))
        (self.args.workdir/'transaction.json').write_text(json.dumps(document()))
        with patch.object(hosted.demo,'chain_status'),patch.object(queue,'account',return_value=(6699,100)),patch.object(queue,'verify_document',return_value={'hash_base64':intent['hash']}),patch.object(hosted.subprocess,'run',side_effect=subprocess.TimeoutExpired('broadcast',90)) as run,patch('sys.stdout',new=io.StringIO()):
            with self.assertRaises(subprocess.TimeoutExpired):hosted.broadcast(self.args)
            self.assertEqual(run.call_count,1)
            result=json.loads((self.args.workdir/'result.json').read_text())
            self.assertEqual(result['state'],'uncertain');self.assertEqual(result['hash'],intent['hash'])

    def test_nonce_change_after_artifact_upload_does_not_attempt_broadcast(self):
        self.args.workdir.mkdir();(self.args.workdir/'intent.json').write_text(json.dumps({'account_number':6699,'sequence':100,'hash':'fixture'}))
        with patch.object(hosted.demo,'chain_status'),patch.object(queue,'account',return_value=(6699,101)),patch('subprocess.run') as run:
            with self.assertRaisesRegex(queue.demo.Refused,'nonce changed'):hosted.broadcast(self.args)
            run.assert_not_called()

    def test_artifact_history_download_reads_only_the_expected_public_intent(self):
        archive=io.BytesIO()
        with zipfile.ZipFile(archive,'w') as z:z.writestr('intent.json',json.dumps({'hash':'public-fixture'}))
        with patch.object(hosted,'api',side_effect=[json.dumps({'artifacts':[{'id':123,'name':hosted.ARTIFACT,'expired':False}]}).encode(),archive.getvalue()]):
            self.assertEqual(hosted.latest_intent()['hash'],'public-fixture')

    def test_failed_intent_history_read_does_not_permit_an_untracked_broadcast(self):
        with patch.object(hosted.subprocess,'run',return_value=subprocess.CompletedProcess([],1,b'',b'permission denied')):
            with self.assertRaisesRegex(queue.demo.Refused,'no broadcast'):hosted.latest_intent()

    def test_workflow_durably_uploads_intent_before_broadcast_and_always_cleans_signed_calls(self):
        workflow=(Path(__file__).resolve().parents[2]/'.github/workflows/attester.yml').read_text()
        self.assertLess(workflow.index('Durably retain Demo intent'),workflow.index('Broadcast the known Demo hash'))
        self.assertIn("steps.demo-intent.outcome == 'success'",workflow)
        self.assertIn('actions: read',workflow)
        self.assertIn('Remove signed calls from the ephemeral runner',workflow)
        self.assertNotIn('IMARA_DEV_MNEMONIC',workflow)

if __name__=='__main__':unittest.main()
