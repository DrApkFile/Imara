from datetime import datetime, timezone
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import dispatch_local as local
import schedule

NOW = datetime(2026, 12, 12, 11, 12, tzinfo=timezone.utc)

class LocalDispatchTests(unittest.TestCase):
    def run_record(self, status='completed', conclusion='success', at='2026-12-12T11:07:01Z'):
        return {'databaseId': 123, 'status': status, 'conclusion': conclusion, 'createdAt': at}

    def test_completed_or_active_round_is_not_dispatched_twice(self):
        for status in ['queued', 'in_progress', 'waiting', 'pending', 'requested', 'completed']:
            self.assertEqual(local.decide([self.run_record(status)], NOW)[0], 'skip')

    def test_failed_round_and_older_rounds_allow_the_backup(self):
        for runs in ([], [self.run_record(conclusion='failure')], [self.run_record(at='2026-12-12T10:57:00Z')]):
            self.assertEqual(local.decide(runs, NOW)[0], 'dispatch')

    def test_midnight_slot_is_from_the_previous_hour(self):
        now = datetime(2026, 12, 13, 0, 2, tzinfo=timezone.utc)
        self.assertEqual(local.cloudflare_slot(now), datetime(2026, 12, 12, 23, 47, tzinfo=timezone.utc))

    def test_paused_window_never_calls_github(self):
        with patch.object(schedule, 'utcnow', return_value=schedule.PRIMARY_END), patch.object(local.subprocess, 'run') as run:
            record = {};local.execute('gh', record)
            self.assertEqual(record['decision'], 'paused');run.assert_not_called()

    def test_backup_dispatch_pins_repo_workflow_branch_and_records_source(self):
        with patch.object(schedule, 'utcnow', return_value=NOW):
            calls = []
            def run(command, **kwargs):
                calls.append(command)
                return subprocess.CompletedProcess(command, 0, '[]' if command[1]=='run' else '')
            record = {};local.execute('gh', record, run)
        self.assertEqual(record['decision'], 'dispatched')
        for command in calls:
            self.assertEqual(command[command.index('--repo')+1], 'DrApkFile/Imara')
        self.assertEqual(calls[1][calls[1].index('--ref')+1], 'main')
        self.assertIn('trigger_source=local-backup', calls[1])
        self.assertNotIn('gnokey', json.dumps(calls))

    def test_unknown_run_history_does_not_blindly_dispatch(self):
        with patch.object(schedule, 'utcnow', return_value=NOW):
            run = unittest.mock.Mock(return_value=subprocess.CompletedProcess([], 1, 'unavailable'))
            with self.assertRaisesRegex(RuntimeError, 'did not dispatch'):local.execute('gh', {}, run)
            self.assertEqual(run.call_count, 1)

    def test_dispatch_timeout_is_not_retried(self):
        with patch.object(schedule, 'utcnow', return_value=NOW):
            run = unittest.mock.Mock(side_effect=[subprocess.CompletedProcess([],0,'[]'),subprocess.TimeoutExpired('gh',30)])
            with self.assertRaises(subprocess.TimeoutExpired):local.execute('gh', {}, run)
            self.assertEqual(run.call_count, 2)

    def test_main_logs_failures_and_keeps_private_log_permissions(self):
        with tempfile.TemporaryDirectory() as root, patch.object(local, 'execute', side_effect=RuntimeError('unavailable')), patch('sys.stdout', new=io.StringIO()) as output:
            self.assertEqual(local.main(['--state-dir', root]), 1)
            self.assertIn('ATTESTER BACKUP FAILED', output.getvalue())
            self.assertEqual((Path(root)/'dispatch.log').stat().st_mode & 0o777, 0o600)

    def test_timer_is_offset_from_cloudflare_persistent_and_windowed(self):
        root = Path(__file__).resolve().parents[2]
        text = (root/'scripts/systemd/imara-attester-trigger.timer').read_text()
        self.assertIn('*:12,32,52:00 UTC', text);self.assertIn('Persistent=true',text)
        self.assertIn('2026-12-16 00..12:',text);self.assertIn('2026-12-18 ',text)
        self.assertNotIn('2026-12-19 ',text)
