"""Bounded, pre-signed Onyx Demo calls. No wallet key is ever restored in CI."""
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zlib

import demo_local as demo
import demo_schedule as schedule

CHUNKS = tuple('IMARA_DEMO_QUEUE_'+str(n) for n in range(1, 9))
MANIFEST = Path(__file__).with_name('demo_queue_manifest.json')
MAX_CALLS = 2048
EXPECTED = {'@type': '/vm.m_call', 'caller': demo.ADDRESS, 'send': '',
            'max_deposit': '10000ugnot', 'pkg_path': demo.REALM,
            'func': 'SetDemoPrice', 'args': ['100000000']}
FEE = {'gas_wanted': '20000000', 'gas_fee': '25000ugnot'}

def validate_document(document):
    if (set(document) != {'msg', 'fee', 'signatures', 'memo'} or
            document['msg'] != [EXPECTED] or document['fee'] != FEE or document['memo'] or
            not isinstance(document['signatures'], list) or len(document['signatures']) != 1):
        raise demo.Refused('Queue document differs from the fixed, zero-send Onyx Demo call')

def validate_manifest(manifest):
    if (manifest.get('version') != 1 or manifest.get('chain') != 'onyx-1' or
            manifest.get('address') != demo.ADDRESS or manifest.get('cutoff') != schedule.PRIMARY_END.isoformat() or
            not 1 <= manifest.get('chunks', 0) <= len(CHUNKS) or
            not 1 <= manifest.get('chunk_start', 1) <= len(CHUNKS) or
            manifest.get('chunk_start', 1)+manifest.get('chunks', 0)-1 > len(CHUNKS) or
            not 1 <= manifest.get('count', 0) <= MAX_CALLS or
            manifest.get('start_sequence', -1) < 0 or manifest.get('account_number', -1) < 0):
        raise demo.Refused('Invalid Onyx Demo queue manifest')

def decode(manifest, environment):
    validate_manifest(manifest)
    start = manifest.get('chunk_start', 1)-1
    blob = ''.join(environment.get(name, '') for name in CHUNKS[start:start+manifest['chunks']])
    if len(blob) > 320000 or hashlib.sha256(blob.encode()).hexdigest() != manifest['sha256']:
        raise demo.Refused('Demo queue secrets are missing, incomplete or do not match the manifest')
    inflater = zlib.decompressobj()
    raw = inflater.decompress(base64.b64decode(blob, validate=True), 2000001)
    if len(raw) > 2000000 or not inflater.eof or inflater.unused_data:
        raise demo.Refused('Invalid/oversized Demo queue')
    rows = json.loads(raw)
    if not isinstance(rows, list) or len(rows) != manifest['count']:
        raise demo.Refused('Demo queue length differs from manifest')
    for row in rows: validate_document(row)
    return rows

def account():
    value = json.loads(demo.query('auth/accounts/'+demo.ADDRESS))['BaseAccount']
    if value.get('address') != demo.ADDRESS: raise demo.Refused('Unexpected Onyx account')
    return int(value['account_number']), int(value['sequence'])

def verify_document(path, number, sequence, verifier):
    result = subprocess.run([str(verifier), str(path), str(number), str(sequence)],
                            capture_output=True, text=True, timeout=20, env=demo.clean_environment())
    if result.returncode: raise demo.Refused('Pre-signed Onyx signature failed verification')
    proof = json.loads(result.stdout)
    if (proof.get('chain') != 'onyx-1' or proof.get('signer') != demo.ADDRESS or
            proof.get('account_number') != number or proof.get('account_sequence') != sequence or
            proof.get('signature_verified') is not True):
        raise demo.Refused('Pre-signed transaction belongs to another chain/account/nonce')
    return proof

def build(args):
    """Local signing only. Upload signed calls, never the key or passphrase."""
    if os.environ.get('GITHUB_ACTIONS') == 'true': raise demo.Refused('Queue signing is local only')
    schedule.require_window()
    if not 1 <= args.count <= MAX_CALLS: raise demo.Refused('Queue count must be between 1 and '+str(MAX_CALLS))
    if args.workdir.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        raise demo.Refused('Signed queue backups must be outside the repository')
    args.workdir.mkdir(mode=0o700, parents=True, exist_ok=False)
    demo.chain_status({});number, start = account()
    if (demo.STATE/'pending.json').exists() or list(demo.TOPUP_STATE.glob('*.pending.json')):
        raise demo.Refused('Reconcile existing local intents before preparing a queue')
    password_file = Path.home()/'.config/imara-onyx/imara-dev.passphrase'
    if password_file.is_symlink() or password_file.stat().st_mode & 0o077:
        raise demo.Refused('Unsafe local passphrase permissions')
    password = password_file.read_text().strip()
    signer=args.workdir/'local-presigner'
    built=subprocess.run(['go','-C',str(Path.home()/'.gno/src'),'build','-p=1','-o',str(signer),
                          str(Path(__file__).with_name('demo_presign.go'))],capture_output=True,timeout=300,
                         env={**demo.clean_environment(),'GOMAXPROCS':'2','GOMEMLIMIT':'512MiB'})
    if built.returncode: raise demo.Refused('Local batch signer build failed')
    queue_path=args.workdir/'signed-calls.json'
    result=subprocess.run([str(signer),str(Path.home()/'.config/gno'),str(queue_path),str(number),str(start),str(args.count)],
                          input=password+'\n',text=True,capture_output=True,timeout=120,env=demo.clean_environment())
    if result.returncode: raise demo.Refused('Local fixed-call signing failed; no broadcast')
    rows=json.loads(queue_path.read_text())
    if len(rows)!=args.count: raise demo.Refused('Incorrect signed queue length')
    for sequence,document in enumerate(rows,start):
        path = args.workdir/'signing.json'
        validate_document(document);demo.write_json(path,document)
        verify_document(path, number, sequence, args.verifier)
        if (sequence-start+1) % 100 == 0: print('Locally verified signed calls:', sequence-start+1, flush=True)
    blob = base64.b64encode(zlib.compress(json.dumps(rows, separators=(',', ':')).encode(), 9)).decode()
    chunks = [blob[n:n+40000] for n in range(0,len(blob),40000)]
    manifest = {'version':1, 'chain':'onyx-1', 'address':demo.ADDRESS,
                'account_number':number, 'start_sequence':start, 'count':len(rows),
                'chunks':len(chunks), 'chunk_start':args.chunk_start,
                'sha256':hashlib.sha256(blob.encode()).hexdigest(),
                'cutoff':schedule.PRIMARY_END.isoformat(), 'created_at':datetime.now(timezone.utc).isoformat()}
    validate_manifest(manifest)
    demo.write_json(args.workdir/'manifest.json', manifest)
    for name, chunk in zip(CHUNKS[args.chunk_start-1:], chunks):
        path=args.workdir/(name+'.txt');demo.write_json(path, chunk)
        if args.upload:
            result=subprocess.run(['gh','secret','set',name,'--repo','DrApkFile/Imara'],
                                  input=chunk, text=True, capture_output=True, timeout=30)
            if result.returncode: raise demo.Refused('Signed queue Secret upload failed: '+name)
    (args.workdir/'signing.json').unlink(missing_ok=True)
    print(json.dumps(manifest, indent=2))
    return manifest

if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--count',type=int,default=768)
    parser.add_argument('--chunk-start',type=int,choices=range(1,9),default=1,
                        help='first Secret slot; use unused slots for an uninterrupted rotation')
    parser.add_argument('--workdir',type=Path,required=True)
    parser.add_argument('--verifier',type=Path,required=True)
    parser.add_argument('--gnokey',default=str(Path.home()/'.gno/bin/gnokey'))
    parser.add_argument('--upload',action='store_true')
    build(parser.parse_args())
