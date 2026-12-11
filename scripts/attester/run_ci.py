#!/usr/bin/env python3
"""Restore only the three expected testnet keys, run once, and remove the keybase."""
import argparse
import os
from pathlib import Path
import secrets
import shutil
import signal
import subprocess
import sys

from bot import KEYS, clean_environment
import schedule

SECRET_NAMES = tuple(f'IMARA_ATTESTER_{i}_MNEMONIC' for i in range(1, 4))

def redact(text, values):
    for value in values:
        if value:
            text = text.replace(value, '[REDACTED]')
    return text

def execute(gnokey, workdir, mnemonics, run=subprocess.run):
    """The workdir must be new; never touch a user's existing keybase."""
    schedule.require_window()
    if len(mnemonics) != 3 or any(len(m.split()) != 24 for m in mnemonics):
        raise ValueError('all three 24-word mnemonic secrets are required')
    workdir.mkdir(mode=0o700, parents=False, exist_ok=False)
    passwords = [secrets.token_urlsafe(48) for _ in KEYS]
    sensitive = [*mnemonics, *passwords]
    try:
        keybase, password_dir = workdir / 'keybase', workdir / 'passwords'
        password_dir.mkdir(mode=0o700)
        for (name, address), mnemonic, password in zip(KEYS, mnemonics, passwords):
            schedule.require_window()
            result = run([gnokey, 'add', '-home', str(keybase), '-recover', '-nobackup',
                          '-insecure-password-stdin', name], input=mnemonic + '\n' + password + '\n' + password + '\n',
                         text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         timeout=30, env=clean_environment())
            if result.returncode or f'{name} (local) - addr: {address} ' not in result.stdout:
                raise RuntimeError(name + ': restoration failed or mnemonic gives wrong address')
            path = password_dir / (name + '.passphrase')
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'w') as output:
                output.write(password + '\n')
        # The child receives neither mnemonic environment variables nor mnemonic files.
        result = run([sys.executable, str(Path(__file__).with_name('bot.py')),
                      '--submit', '--gnokey', gnokey, '--keybase', str(keybase),
                      '--password-dir', str(password_dir)],
                     text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                     timeout=300, env=clean_environment())
        print(redact(result.stdout, sensitive), end='', flush=True)
        return result.returncode
    finally:
        shutil.rmtree(workdir)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gnokey', default='gnokey')
    parser.add_argument('--workdir', type=Path, required=True)
    args = parser.parse_args()
    mnemonics = [os.environ.pop(name, '').strip() for name in SECRET_NAMES]
    def interrupted(signum, frame):
        raise SystemExit(128 + signum)
    signal.signal(signal.SIGTERM, interrupted)
    try:
        return execute(args.gnokey, args.workdir, mnemonics)
    except Exception as error:
        # Never print gnokey's restoration stdout, stderr or stdin, including on error.
        print(redact('Attester run failed: ' + str(error), mnemonics), file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
