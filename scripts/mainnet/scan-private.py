#!/usr/bin/env python3
"""Check tracked/new project files against local private material without displaying it."""
import argparse
import json
from pathlib import Path
import re
import subprocess

root=Path(__file__).resolve().parents[2]
private=[]
for directory in ('imara-mainnet','imara-rehearsal','imara-onyx','imara-attester-trigger'):
 base=Path.home()/'.config'/directory
 if not base.exists():continue
 for path in base.rglob('*'):
  if path.is_file() and (path.suffix in ('.mnemonic','.passphrase') or path.name=='manual.token'):
   value=path.read_bytes().strip()
   if len(value)>12:private.append(value)
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--changed',action='store_true')
args=parser.parse_args()
commands=([['git','diff','--name-only','-z'],['git','ls-files','--others','--exclude-standard','-z']] if args.changed else [['git','ls-files','--cached','--others','--exclude-standard','-z']])
paths=set(path for command in commands for path in subprocess.check_output(command,cwd=root).split(b'\0'))
found=[];checked=0
for raw in paths:
 if not raw:continue
 path=root/raw.decode()
 if not path.is_file():continue
 data=path.read_bytes();checked+=1
 if any(value in data for value in private) or re.search(rb'github_pat_[A-Za-z0-9_]{40,}|ghp_[A-Za-z0-9]{36}',data):found.append(str(path.relative_to(root)))
print(json.dumps({'files_checked':checked,'private_values_checked':len(private),'matching_files':found}))
raise SystemExit(bool(found))
