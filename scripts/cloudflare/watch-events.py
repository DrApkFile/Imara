#!/usr/bin/env python3
"""Persist only our public dispatch log fields; discard request headers and raw tail events."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import time

FIELDS = ('event', 'origin', 'planned_at', 'actual_at', 'workflow', 'ref', 'decision', 'status', 'github_request_id', 'error_kind', 'transport_reason')

def public_events(trace):
    records = []
    for log in trace.get('logs', []):
        for message in log.get('message', []):
            if not isinstance(message, str):continue
            try:value = json.loads(message)
            except ValueError:continue
            if not isinstance(value, dict) or value.get('event') != 'github_dispatch':continue
            if value.get('origin') not in ('manual', 'cloudflare'):continue
            if value.get('workflow') != 'DrApkFile/Imara:attester.yml' or value.get('ref') != 'main':continue
            records.append({key:value.get(key) for key in FIELDS})
    return records

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--minutes', type=int, default=95)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    args.output.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + args.minutes * 60
    while time.monotonic() < deadline:
        command = ['node', str(root/'node_modules/wrangler/bin/wrangler.js'), 'tail',
                   '--config', str(root/'wrangler.toml'), '--format', 'json']
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=root)
        buffer = ''
        try:
            for line in process.stdout:
                if time.monotonic() >= deadline:break
                if not buffer and not line.lstrip().startswith('{'):
                    if 'Connected to ' in line or 'Successfully created tail' in line:
                        args.output.with_suffix('.state.json').write_text(json.dumps({'connected':True,'at':datetime.now(timezone.utc).isoformat()})+'\n')
                    continue
                buffer += line
                if len(buffer) > 2000000:buffer = '';continue
                try:trace = json.loads(buffer)
                except ValueError:continue
                buffer = ''
                for record in public_events(trace):
                    record['observed_at'] = datetime.now(timezone.utc).isoformat()
                    with args.output.open('a') as stream:stream.write(json.dumps(record)+'\n')
                    print(json.dumps(record), flush=True)
        finally:
            process.terminate()
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.kill();process.wait()
        if time.monotonic() < deadline:time.sleep(2)

if __name__ == '__main__':main()
