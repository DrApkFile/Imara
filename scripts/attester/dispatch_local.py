#!/usr/bin/env python3
"""Dispatch the pinned GitHub attester workflow as a local backup; never sign here."""
import argparse
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

import schedule
import bot
from posting import posting_plan

REPO = 'DrApkFile/Imara'
WORKFLOW = 'attester.yml'
STATE = Path.home() / '.local/state/imara/attester-trigger'

def cloudflare_slot(now):
    hour = now.replace(minute=0, second=0, microsecond=0)
    from datetime import timedelta
    candidates = [hour + timedelta(minutes=minute) for minute in schedule.CLOUDFLARE_MINUTES]
    candidates += [hour - timedelta(hours=1) + timedelta(minutes=minute) for minute in schedule.CLOUDFLARE_MINUTES]
    return max(value for value in candidates if value <= now)

def decide(runs, now):
    slot = cloudflare_slot(now)
    for run in runs:
        created = datetime.fromisoformat(run['createdAt'].replace('Z', '+00:00'))
        if not slot <= created <= now:
            continue
        if run['status'] in ('queued', 'in_progress', 'waiting', 'pending', 'requested'):
            return 'skip', 'a dispatch for this round is already active', run['databaseId']
        if run['status'] == 'completed' and run['conclusion'] == 'success':
            return 'skip', 'this round already completed successfully', run['databaseId']
    return 'dispatch', 'no successful or active dispatch for this round', None

def execute(gh, record, run=None):
    run = subprocess.run if run is None else run
    if not schedule.active_window():
        record.update(decision='paused', reason='outside approved Onyx windows')
        return
    now = schedule.utcnow()
    listing = run([gh, 'run', 'list', '--repo', REPO, '--workflow', WORKFLOW, '--branch', 'main', '--limit', '10',
                   '--json', 'databaseId,status,conclusion,createdAt'], text=True, capture_output=True, timeout=30)
    if listing.returncode:
        raise RuntimeError('GitHub run history unavailable; backup did not dispatch')
    runs = json.loads(listing.stdout)
    if not isinstance(runs, list):
        raise ValueError('invalid GitHub run history')
    decision, reason, existing = decide(runs, now)
    if decision == 'skip' and reason == 'this round already completed successfully':
        # A successful all-skip job does not guarantee the signer is still below
        # its heartbeat five minutes later. Read only; signing stays in GitHub.
        try:
            height, samples = bot.read_posting_state()
            _, _, fixed = bot.collect()
            plan = posting_plan(bot.KEYS, fixed, height, samples)
            record['posting_decisions'] = list(plan.values())
            if any(item['decision'] == 'post' for item in plan.values()):
                decision, reason = 'dispatch', 'a signer now needs a heartbeat or market-move post'
        except Exception as error:
            decision, reason = 'dispatch', 'local read check failed; GitHub must independently verify before signing'
            record['local_read_error'] = str(error)
    record.update(decision=decision, reason=reason, existing_run=existing,
                  planned_cloudflare_slot=cloudflare_slot(now).isoformat())
    if decision == 'skip':
        return
    schedule.require_window()
    requested = schedule.utcnow().isoformat()
    command = [gh, 'workflow', 'run', WORKFLOW, '--repo', REPO, '--ref', 'main',
               '-f', 'trigger_source=local-backup', '-f', 'trigger_time=' + requested]
    record['command'] = command
    result = run(command, text=True, capture_output=True, timeout=30)
    if result.returncode:
        raise RuntimeError('GitHub backup dispatch not confirmed; no automatic retry')
    record.update(requested_at=requested, decision='dispatched')

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gh', default='gh')
    parser.add_argument('--state-dir', type=Path, default=STATE)
    args = parser.parse_args(argv)
    args.state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    record = {'event': 'local_dispatch', 'actual_at': datetime.now(timezone.utc).isoformat(),
              'workflow': REPO + ':' + WORKFLOW, 'ref': 'main'}
    fd = os.open(args.state_dir / 'dispatch.lock', os.O_CREAT | os.O_WRONLY, 0o600)
    code = 0
    try:
        try:fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:record.update(decision='skip', reason='backup already running')
        else:execute(args.gh, record)
    except Exception as error:
        record.update(decision='failed', reason=str(error));code = 1
    finally:
        os.close(fd)
        output = json.dumps(record)
        log = os.open(args.state_dir / 'dispatch.log', os.O_CREAT | os.O_WRONLY | os.O_APPEND, 0o600)
        with os.fdopen(log, 'a') as stream:stream.write(output + '\n')
        print(('ATTESTER BACKUP FAILED: ' if code else '') + output, flush=True)
    return code

if __name__ == '__main__':
    sys.exit(main())
