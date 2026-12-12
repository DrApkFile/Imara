#!/usr/bin/env python3
"""Create a private manual-invocation credential for this Worker only; never display it."""
from pathlib import Path
import os
import secrets
import subprocess
import sys

root = Path(__file__).resolve().parent
private = Path.home() / '.config/imara-attester-trigger'
private.mkdir(parents=True, exist_ok=True, mode=0o700)
path = private / 'manual.token'
if not path.exists():
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as stream:stream.write(secrets.token_urlsafe(48) + '\n')
if path.is_symlink() or path.stat().st_mode & 0o077:
    raise SystemExit('Manual invocation token must be a private regular file')
value = path.read_text().strip()
result = subprocess.run(['node', str(root/'node_modules/wrangler/bin/wrangler.js'), 'secret', 'put',
    'MANUAL_TRIGGER_TOKEN', '--config', str(root/'wrangler.toml'), '--name', 'imara-attester-trigger'],
    input=value+'\n', capture_output=True, text=True, timeout=180, cwd=root)
print((result.stdout + result.stderr).replace(value, '[REDACTED]'), end='')
sys.exit(result.returncode)
