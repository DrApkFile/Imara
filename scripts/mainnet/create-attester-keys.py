#!/usr/bin/env python3
"""Create separate local attester keys and verify private backups without printing secrets."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import tempfile


def private_write(path, text):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as stream:
        stream.write(text)


def create(network, gnokey):
    root = Path.home() / '.config' / ('imara-' + network)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    root.chmod(0o700)
    manifest = root / 'attesters.json'
    if manifest.exists():
        return json.loads(manifest.read_text())
    backup = root / 'attesters'
    backup.mkdir(mode=0o700, exist_ok=False)
    records = []
    for index in range(1, 4):
        name = f'imara-{network}-attester-{index}'
        password = secrets.token_urlsafe(48)
        result = subprocess.run([gnokey, 'add', '-home', str(root / 'keybase'),
            '-insecure-password-stdin', name], input=password+'\n'+password+'\n',
            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
        # The entire CLI output remains private even if its format changes.
        words = [line.strip() for line in result.stdout.splitlines()
                 if re.fullmatch(r'[a-z]+(?: [a-z]+){23}', line.strip())]
        address = re.search(re.escape(name)+r' \(local\) - addr: (g1[0-9a-z]{38}) ', result.stdout)
        private_write(backup / (name+'.creation-private.log'), result.stdout)
        if result.returncode or len(words) != 1 or not address:
            raise RuntimeError(name+': creation failed; inspect its private local log')
        private_write(backup / (name+'.mnemonic'), words[0]+'\n')
        private_write(backup / (name+'.passphrase'), password+'\n')
        with tempfile.TemporaryDirectory(prefix='imara-key-verification-') as temporary:
            recovered = subprocess.run([gnokey, 'add', '-home', temporary, '-recover', '-nobackup',
                '-insecure-password-stdin', name], input=words[0]+'\n'+password+'\n'+password+'\n',
                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
            if recovered.returncode or f'{name} (local) - addr: {address[1]} ' not in recovered.stdout:
                raise RuntimeError(name+': private backup recovery check failed')
        records.append({'name':name, 'address':address[1]})
    private_write(manifest, json.dumps(records, indent=2)+'\n')
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('network', choices=('mainnet','rehearsal'))
    parser.add_argument('--gnokey', default=str(Path.home()/'.gno/bin/gnokey'))
    args = parser.parse_args()
    try:
        for entry in create(args.network, args.gnokey):
            print(entry['name']+' '+entry['address'])
    except Exception as error:
        # Never include subprocess output or its stdin in an exception.
        print(type(error).__name__+': key setup incomplete; private files were preserved')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
