#!/usr/bin/env python3
"""Record authorized R6 operations. Private signing inputs never enter evidence."""
import argparse, datetime, json, os, re, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'evidence/r6'

def run(label, command, key=None, timeout=180):
    path = OUT / (label + '.json')
    if path.exists(): raise RuntimeError('Evidence exists; reconcile before retrying: ' + str(path))
    env = os.environ.copy()
    env['PATH'] = str(Path.home()/'.gno/bin') + os.pathsep + env['PATH']
    env['GNOROOT'] = str(Path.home()/'.gno/src')
    secret = None
    if key:
        private = Path.home()/'.config/imara-onyx'
        if key != 'imara-dev': private /= 'attesters'
        secret = (private/(key+'.passphrase')).read_bytes()
        env['IMARA_SPIKE_PASSWORD_STDIN'] = '1'
    record = {'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'command':command}
    try:
        p = subprocess.run(command,input=secret,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env,timeout=timeout,cwd=ROOT)
        output, code = p.stdout,p.returncode
    except subprocess.TimeoutExpired as e:
        output,code=(e.stdout or b''),124
        record['unknown_outcome']=True
    if secret: output=output.replace(secret.strip(),b'[REDACTED]')
    text=output.decode()
    record.update(output=text,exit_code=code)
    for field,pattern in [('tx_hash',r'TX HASH:\s*(\S+)'),('height',r'HEIGHT:\s*(\d+)')]:
        match=re.search(pattern,text)
        record[field]=match.group(1) if match else None
    path.write_text(json.dumps(record,indent=2)+'\n')
    print(text,flush=True)
    if code: raise RuntimeError('Command failed; inspect '+str(path))
    return record

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('label'); parser.add_argument('--key'); parser.add_argument('--timeout',type=int,default=180); parser.add_argument('command',nargs=argparse.REMAINDER)
    a=parser.parse_args(); run(a.label,a.command,a.key,a.timeout)
