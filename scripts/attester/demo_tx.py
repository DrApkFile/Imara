"""Prepare/sign an exact local Demo transaction; persist its hash before one broadcast."""
import json
import os
from pathlib import Path
import subprocess
import time

def prepare(args, record, password, run=subprocess.run):
    import demo_local as demo
    expected = {'@type': '/vm.m_call', 'caller': demo.ADDRESS, 'send': '',
                'max_deposit': '10000ugnot', 'pkg_path': demo.REALM,
                'func': 'SetDemoPrice', 'args': ['100000000']}
    return prepare_document(args, record, password, demo.command(args), expected, run)

def prepare_document(args, record, password, command, expected, run=subprocess.run):
    import demo_local as demo
    if os.environ.get('GITHUB_ACTIONS') == 'true': raise demo.Refused('imara-dev signing is LOCAL ONLY')
    account = json.loads(demo.query('auth/accounts/' + demo.ADDRESS))['BaseAccount']
    if account.get('address') != demo.ADDRESS:
        raise demo.Refused('Demo account read returned another address')
    number, sequence = int(account['account_number']), int(account['sequence'])
    if number < 0 or sequence < 0:
        raise demo.Refused('invalid Demo account number/sequence')
    # Recheck the selected endpoint's identity before any signing.
    demo.chain_status(record)
    path = args.state_dir / ('signed-' + str(time.time_ns()) + '.json')
    command = list(command)
    command[command.index('-broadcast')] = '-broadcast=false'
    record['unsigned_command'] = command
    created = run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                  timeout=30, env=demo.clean_environment())
    if created.returncode:
        raise demo.Refused('unsigned Demo document could not be prepared; nothing broadcast')
    document = json.loads(created.stdout)
    if (document.get('msg') != [expected] or document.get('fee') != {'gas_wanted': '20000000', 'gas_fee': '25000ugnot'}
            or document.get('signatures') or document.get('memo')):
        raise demo.Refused('unsigned Demo transaction differs from approved command/caps')
    demo.write_json(path, document)
    sign = [args.gnokey, 'sign', '-home', str(args.keybase), '-insecure-password-stdin',
            '-tx-path', str(path), '-chainid', 'onyx-1', '-account-number', str(number),
            '-account-sequence', str(sequence), 'imara-dev']
    record['sign_command'] = sign
    signed = run(sign, input=password + '\n', text=True, stdout=subprocess.PIPE,
                 stderr=subprocess.STDOUT, timeout=30, env=demo.clean_environment())
    if signed.returncode:
        raise demo.Refused('Demo document signing failed; nothing broadcast')
    hashed = run(['go', '-C', str(Path.home()/'.gno/src'), 'run',
                  str(Path(__file__).with_name('tx_hash.go')), str(path), str(number), str(sequence)],
                 text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                 timeout=120, env=demo.clean_environment())
    if hashed.returncode:
        raise demo.Refused('signed Demo document verification failed; nothing broadcast')
    proof = json.loads(hashed.stdout)
    if (proof.get('chain') != 'onyx-1' or proof.get('signer') != demo.ADDRESS or
            proof.get('account_number') != number or proof.get('account_sequence') != sequence or
            proof.get('signature_verified') is not True or len(proof.get('hash_base64', '')) != 44):
        raise demo.Refused('invalid signed Demo transaction hash/identity')
    # Signing must not have changed the reviewed payload or fee.
    signed_document = json.loads(path.read_text())
    if signed_document.get('msg') != [expected] or signed_document.get('fee') != document['fee']:
        raise demo.Refused('signed document changed the approved payload')
    record.update(tx_hash=proof['hash_base64'], account_number=number, account_sequence=sequence,
                  signed_document=str(path), signature_verified=True)
    return [args.gnokey, 'broadcast', '-home', str(args.keybase),
            '-remote', demo.selected_rpc(), str(path)]
